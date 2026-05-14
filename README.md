# ShoeSync Pro: Event Logistics Automator

ShoeSync Pro is a high-performance Django web application designed to automate the assignment and tracking of shoe sizes for event attendees. It simplifies complex logistics by merging master attendee lists with disparate vendor inventory files using intelligent data matching.

## 🚀 Key Features

*   **Intelligent Data Merging**: Automatically matches attendees to shoe sizes across multiple Excel files using standardized phone number logic.
*   **Data Normalization**: Handles messy contact data, including '91' country code prefixes, scientific notation, and varied formatting.
*   **Real-time Analytics Dashboard**:
    *   **Live Stats**: Track match rates, missing sizes, and total attendee counts.
    *   **Status Breakdown**: Granular reporting for 'Follow-up', 'Positive', and 'Un Touched Leads'.
    *   **Visual Distribution**: Interactive Chart.js bars showing shoe size demand across the event.
*   **Automated Logistics Export**: Generates a unified, "ready-for-production" Excel file containing all merged attendee data.
*   **Multi-Sheet Processing**: Scans every sheet in provided Excel files to ensure no data is missed.

## 🛠️ Tech Stack

*   **Backend**: Python 3.12, Django 5.x
*   **Data Science**: Pandas, OpenPyXL (Excel processing)
*   **Frontend**: Modern HTML5, Vanilla CSS (Glassmorphism UI), Chart.js
*   **Environment**: Virtualenv / Pip

## 📂 Project Structure

*   `dashboard/`: Core logic for file processing and visualization.
*   `media/`: Storage for uploaded main files, shoe size lists, and generated results.
*   `shoe_event_project/`: Project configuration and settings.

## ⚙️ How It Works

1.  **Upload**: Provide the "Main Attendee List" and one or more "Shoe Size Files".
2.  **Process**: The system cleans all phone numbers and builds a mapping of sizes.
3.  **Analyze**: View real-time stats and distributions on the dashboard.
4.  **Export**: Download the `merged_result_*.xlsx` file for your logistics team.
