# Leaveease - Leave Management System

🚀 A modern Leave Management System built with **Django** and **Tailwind CSS**.  
It supports employee and admin dashboards, leave requests, reports, and secure authentication.

---

## ✨ Features

- 🔑 **Authentication**
  - User login & registration
  - Password reset via email
  - Role-based access (Admin & Employee)

- 🖥️ **Dashboards**
  - **Employee Dashboard**: View leave balance, apply for leave, track history
  - **Admin Dashboard**: Manage users, approve/reject leave, view reports & analytics

- 📊 **Reports**
  - Leave status distribution
  - Leave type trends
  - Top employees by leave
  - Export reports to **PDF** or view in **XML**

- ⚙️ **User Management**
  - Admin can add, edit, and delete employees
  - Employees can update their profiles

---

## 🛠️ Tech Stack

- **Backend**: Django 4.1, Python 3.10 
- **Frontend**: Tailwind CSS + Bootstrap  
- **Database**: PostgreSQL  
- **Reports**: ReportLab for PDF, XML Export  

---

## 🚀 Setup Instructions

### 1. Clone the repository
```bash
git clone https://github.com/kevinkevo/Leavease-Leave-Management-System-.git


python3 -m venv venv
source venv/bin/activate   # For Linux/Mac
venv\Scripts\activate      # For Windows


pip install -r requirements.txt


##Create a .env file in the root:
SECRET_KEY=your_secret_key
DEBUG=True
DATABASE_NAME=leaveease_db
DATABASE_USER=postgres
DATABASE_PASSWORD=your_password
DATABASE_HOST=localhost
DATABASE_PORT=5432
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=your_email@example.com
EMAIL_HOST_PASSWORD=your_email_password
EMAIL_USE_TLS=True

python manage.py migrate
python manage.py runserver

##👨‍💻 Author

Developed with ❤️ by kevin kevo a.k.a mrhacker 