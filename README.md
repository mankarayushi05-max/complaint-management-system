# Complaint Management System (Flask)

A web-based Complaint Management System built using Flask (Python) and MySQL. This application allows users to submit complaints, track them using a unique tracking ID, and manage them through user and admin dashboards.

🚀 Features

* ➕ Submit complaints with unique tracking ID
* 🔍 Track complaint using tracking ID
* 👤 User registration and login system
* 🧾 User dashboard to view personal complaints
* 🛠️ Admin dashboard to manage all complaints
* 🔄 Update complaint status (Pending, In Progress, Resolved, Rejected)
* 🔍 Search complaints by title or user
* 🔃 Sort complaints (Newest, Oldest, Status-based)
* 🔐 Secure password hashing using bcrypt


🛠️ Technologies Used

* Backend: Flask (Python)
* Database: MySQL (PyMySQL)
* Authentication: bcrypt
* Environment Config: python-dotenv
* Frontend: HTML, CSS


📂 Project Structure

* `app.py` – Main Flask application
* `database.py` – Database connection & initialization
* `requirements.txt` – Dependencies
* `.env` – Environment variables
* `templates/` – HTML files (UI)


⚙️ Setup Instructions

1. Install dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Setup MySQL and update `.env` file:

   ```
   MYSQL_HOST=localhost
   MYSQL_USER=root
   MYSQL_PASSWORD=your_password
   MYSQL_DB=complaint_management_system
   SECRET_KEY=your_secret_key
   ```

3. Run the application:

   ```
   python app.py
   ```

4. Open browser:

   ```
   http://127.0.0.1:5000
   ```

🎯 Objective

To build a secure and efficient complaint management system with role-based access (user & admin), real-time tracking, and organized complaint handling.


💡 Future Enhancements

* Email notifications
* File/image upload in complaints
* Analytics dashboard
* Mobile responsive UI

⭐ This project demonstrates a full-stack web application with authentication, role-based access, and advanced complaint management features.
