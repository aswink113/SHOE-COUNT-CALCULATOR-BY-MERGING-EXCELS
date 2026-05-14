import os
import pandas as pd
import re
from django.shortcuts import render, redirect
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse, FileResponse

def clean_phone(phone):
    """Standardize phone number to last 10 digits."""
    if pd.isna(phone) or phone == '':
        return None
    
    try:
        # Handle scientific notation by formatting as float then to string
        if isinstance(phone, (int, float)):
            phone_str = "{:.0f}".format(phone)
        else:
            phone_str = str(phone).strip()
            
        # Keep only digits
        digits = ''.join(filter(str.isdigit, phone_str))
        
        if len(digits) >= 10:
            return digits[-10:]
        return digits if digits else None
    except:
        return None

def dashboard(request):
    return render(request, 'dashboard/index.html')

def process_files(request):
    if request.method == 'POST' and request.FILES.get('main_file') and request.FILES.getlist('shoe_files'):
        main_file = request.FILES['main_file']
        shoe_files = request.FILES.getlist('shoe_files')

        fs = FileSystemStorage()
        
        # Save main file
        main_path = fs.save(f'main_files/{main_file.name}', main_file)
        main_full_path = os.path.join(settings.MEDIA_ROOT, main_path)
        
        # Dictionary to store phone -> size mapping
        phone_to_size = {}

        for shoe_file in shoe_files:
            # Fallback size from filename (extract digits)
            filename = shoe_file.name.lower()
            detected_size_fallback = "Unknown"
            nums = re.findall(r'\d+', filename)
            if nums:
                detected_size_fallback = nums[0]

            shoe_path = fs.save(f'shoe_size_files/{shoe_file.name}', shoe_file)
            shoe_full_path = os.path.join(settings.MEDIA_ROOT, shoe_path)
            
            try:
                # Read all sheets from the shoe file
                shoe_sheets_dict = pd.read_excel(shoe_full_path, sheet_name=None)
                
                for sheet_name, df_shoe in shoe_sheets_dict.items():
                    phone_col = None
                    size_col = None
                    
                    for col in df_shoe.columns:
                        c = str(col).lower()
                        if 'phone' in c or 'mobile' in c or 'contact' in c:
                            phone_col = col
                        elif 'size' in c:
                            size_col = col
                    
                    if phone_col:
                        for _, row in df_shoe.iterrows():
                            cleaned = clean_phone(row[phone_col])
                            current_size = detected_size_fallback
                            if size_col and not pd.isna(row[size_col]):
                                current_size = str(row[row.index.get_loc(size_col)] if isinstance(df_shoe.columns, pd.MultiIndex) else row[size_col]).strip()
                            
                            if cleaned:
                                # Extract only the first sequence of digits (e.g. 'UK 8 --- 27' -> '8')
                                clean_size = "Unknown"
                                if current_size:
                                    size_match = re.search(r'\d+', str(current_size))
                                    if size_match:
                                        clean_size = size_match.group()
                                
                                phone_to_size[cleaned] = clean_size
            except Exception as e:
                print(f"Error processing {shoe_file.name}: {e}")

        # Process Main File
        try:
            # Read all sheets from the main excel file
            main_sheets_dict = pd.read_excel(main_full_path, sheet_name=None)
            # Combine all sheets into one DataFrame
            df_main = pd.concat(main_sheets_dict.values(), ignore_index=True)
            
            # Find phone column in main
            main_phone_col = None
            for col in df_main.columns:
                c_low = str(col).lower()
                if 'phone' in c_low or 'mobile' in c_low or 'contact' in c_low or 'number' in c_low:
                    main_phone_col = col
                    break
            
            if main_phone_col:
                # Add cleaned phone column for internal matching
                df_main['_cleaned_phone'] = df_main[main_phone_col].apply(clean_phone)
                df_main['Shoe Size'] = df_main['_cleaned_phone'].map(phone_to_size)
                # Drop the temporary column
                df_main.drop(columns=['_cleaned_phone'], inplace=True)
                
                # Find status column
                main_status_col = None
                for col in df_main.columns:
                    c_low = str(col).lower()
                    if 'status' in c_low:
                        main_status_col = col
                        break
                
                # Stats for dashboard
                total_attendees = len(df_main)
                matched_count = df_main['Shoe Size'].notna().sum()
                missing_count = total_attendees - matched_count
                match_rate = round((matched_count / total_attendees * 100), 1) if total_attendees > 0 else 0
                
                # Status breakdown for matched shoes
                follow_up_count = 0
                positive_count = 0
                untouched_count = 0
                others_count = 0
                
                # Size breakdowns by status
                follow_up_sizes = {}
                positive_sizes = {}
                untouched_sizes = {}
                
                if main_status_col:
                    # Convert to string and lowercase for matching
                    df_main['_status_low'] = df_main[main_status_col].astype(str).str.lower()
                    has_shoe = df_main['Shoe Size'].notna()
                    
                    # Masks
                    follow_up_mask = df_main['_status_low'].str.contains('follow up|follow-up', na=False)
                    positive_mask = df_main['_status_low'].str.contains('positive', na=False)
                    untouched_mask = df_main['_status_low'].str.contains('un touched|untouched', na=False)
                    
                    # Overall counts
                    follow_up_count = df_main[follow_up_mask & has_shoe].shape[0]
                    positive_count = df_main[positive_mask & has_shoe].shape[0]
                    untouched_count = df_main[untouched_mask & has_shoe].shape[0]
                    
                    # Detailed size breakdowns
                    def get_size_dist(mask):
                        dist = df_main[mask & has_shoe]['Shoe Size'].value_counts().to_dict()
                        return dict(sorted({str(k): v for k, v in dist.items()}.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 999))

                    follow_up_sizes = get_size_dist(follow_up_mask)
                    positive_sizes = get_size_dist(positive_mask)
                    untouched_sizes = get_size_dist(untouched_mask)
                    
                    # Others are matched ones that don't fall into the above
                    others_count = matched_count - (follow_up_count + positive_count + untouched_count)
                    
                    # Drop temporary column
                    df_main.drop(columns=['_status_low'], inplace=True)
                else:
                    others_count = matched_count

                # Calculate size breakdown from the final export list
                final_size_counts = df_main['Shoe Size'].value_counts().to_dict()
                final_size_counts = {str(k): v for k, v in final_size_counts.items() if k is not None and str(k) != 'nan'}

                # Save result
                output_filename = f"merged_result_{main_file.name}"
                output_path = os.path.join(settings.MEDIA_ROOT, 'output_files', output_filename)
                df_main.to_excel(output_path, index=False)
                
                # Sort size counts numerically for the table
                sorted_size_counts = dict(sorted(final_size_counts.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 999))
                
                context = {
                    'processed': True,
                    'total_attendees': total_attendees,
                    'matched_count': matched_count,
                    'missing_count': missing_count,
                    'match_rate': match_rate,
                    'follow_up_count': follow_up_count,
                    'positive_count': positive_count,
                    'untouched_count': untouched_count,
                    'others_count': others_count,
                    'follow_up_sizes': follow_up_sizes,
                    'positive_sizes': positive_sizes,
                    'untouched_sizes': untouched_sizes,
                    'size_counts': sorted_size_counts,
                    'output_url': f"{settings.MEDIA_URL}output_files/{output_filename}",
                    'output_filename': output_filename
                }
                return render(request, 'dashboard/index.html', context)
        except Exception as e:
            return render(request, 'dashboard/index.html', {'error': f"Error processing main file: {e}"})

    return redirect('dashboard')
