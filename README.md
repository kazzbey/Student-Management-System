# School Register

A Streamlit app for managing student and teacher records and tracking student grades.

## Features

- View student and teacher totals, class averages, subject averages, and top students.
- Search the student and teacher directories.
- Register students and teachers and view their profiles.
- Add or update student grades on a 0–100 scale.
- Save records locally in `School_Data.json`.

## Screenshots

Personal record details are redacted in these screenshots.

### Overview

![Overview dashboard](screenshots/overview.png)

### Student directory

![Student directory](screenshots/students.png)

### Student profile

![Student profile](screenshots/profile.png)

### Register a student

![Student registration form](screenshots/register-student.png)

## Run locally

1. Clone the repository and enter its folder:

   ```bash
   git clone https://github.com/kazzbey/Student-Management-System.git
   cd Student-Management-System
   ```

2. Install the dependencies:

   ```bash
   python -m pip install streamlit pandas
   ```

3. Start the app:

   ```bash
   python -m streamlit run app.py
   ```

Streamlit opens the app at [http://localhost:8501](http://localhost:8501).

## Data and privacy

Records are stored in `School_Data.json` beside the app. This file is ignored by Git so student and teacher information is not included in the repository. A fresh clone starts with an empty register; the file is created when you save your first record.
