# LevelUp - Cyberpunk Esports & Tournament Arena Dashboard

LevelUp is a high-fidelity, premium cyberpunk-themed tournament hosting and player networking platform designed for local esports communities. Featuring vibrant neon visuals, rich micro-animations, real-time interactions, and deep admin controls, LevelUp provides an immersive gaming experience.

---

## 🚀 Tech Stack

*   **Backend Framework**: Python (Flask)
*   **Database Management**: MySQL / MariaDB (PyMySQL)
*   **Security & Encryption**: bcrypt (Password hashing & verification)
*   **Frontend UI/UX**: HTML5, Vanilla CSS3 (custom CSS design system, CSS variables), and Vanilla JavaScript
*   **Session Management**: Flask-Login
*   **Charts & Visualizations**: Chart.js (interactive client-side filtering graphs)
*   **Icons**: FontAwesome v6 (Free)

---

## 👥 User Roles & Permissions

LevelUp supports three distinct roles, each tailored to a specific set of permissions and layouts:

### 1. 👑 Owner (Super Admin)
*   **Central Help Desk Inbox**: A dedicated ticket dashboard built inline to read, respond, and resolve user helpline queries instantly.
*   **Website Logo Change Control**: A sidebar widget allowing the Owner to upload and replace the site logo instantly across all templates without editing code.
*   **Customize Plan Cards**: Full CRUD access to available paid Admin subscription card plans. The Owner can tweak names, prices, durations, features, daily/weekly tournament limits, and customized theme colors.
*   **Interactive Revenue Analytics**: High-fidelity dashboard visualizing subscription sales and tournament commission, complete with an interactive Weekly/Monthly/Yearly Chart.js bar chart.
*   **Member Management**: Override settings to manually promote/demote users, create plans, and assign roles.

### 2. 🛡️ Admin
*   **Tournament Creation**: Full ability to host custom esports tournaments, specify entry fees, participant capacity, rule details, game type, and schedule.
*   **Participant Moderation**: Approve or reject player registrations.
*   **Financial Tracking**: Earn commissions from entry fees and view contribution metrics.

### 3. 🎮 Regular User (Player)
*   **Tournament Grid**: Browse and register for active tournaments, track schedules, and view registration statuses.
*   **Networking & Profiles**: Follow players, click on usernames in leaderboards, and load their public profiles.
*   **Live Chat Section**: Real-time direct messaging with followed users. Features glowing green online presence indicators (pulsing based on activity) and WhatsApp-style numbered unseen message count badges.
*   **Support Helpline**: Create support tickets, outline issues, and read replies directly from the Owner.
*   **Become Admin Selection**: A cyberpunk grid interface to purchase premium cards, upgrade accounts, and host custom tournaments.

---

## 📂 Project Structure & Folder Layout

```text
levelup-arena/
├── config.py                 # Flask configuration (DB variables, secrets)
├── app.py                    # Main Flask application, API routes, and DB initialization
├── schema.sql                # Complete database structure and relations
├── static/
│   ├── css/
│   │   └── style.css         # Styling system (neon variables, scrollbars, micro-animations)
│   ├── js/
│   │   └── main.js           # AJAX updates, search filters, and polling intervals (12s)
│   └── uploads/              # Dynamic upload directory (avatars, custom website logos, chat media)
└── templates/
    ├── base.html             # Master skeleton page and navbar
    ├── auth.html             # Premium login and registration page
    ├── user/
    │   ├── home.html         # User dashboard overview and leaderboards
    │   ├── chat.html         # Live chat sidebar and message thread
    │   ├── helpline.html     # User Helpline support ticketing interface
    │   └── admin_plans.html  # Cyberpunk "Become Admin" subscription plan cards selection grid
    ├── admin/
    │   ├── home.html         # Admin tournament creator and overview panel
    │   └── leaderboard.html  # Admin esports leaderboard stats
    └── owner/
        ├── home.html         # Super Admin control center and support inbox
        └── revenue.html      # Owner revenue analytics, Chart.js, and Plan customizer
```

---

## ⚙️ Setup & Installation Instructions

Follow these step-by-step instructions to get the LevelUp Esports Arena up and running locally:

### 1. Prerequisites
Ensure you have the following installed on your system:
*   Python 3.8 or higher
*   MySQL Server / MariaDB Server

### 2. Clone the Repository
Open your terminal inside your project directory:
```bash
git clone <repository_url>
cd levelup-arena
```

### 3. Create a Virtual Environment & Install Dependencies
```bash
python -m venv venv
# On Windows
venv\Scripts\activate
# On macOS/Linux
source venv/bin/activate

pip install flask pymysql bcrypt flask-login werkzeug
```

### 4. Configure Database Credentials
Create or edit the `config.py` file in the root workspace folder to match your local MySQL settings:
```python
class Config:
    SECRET_KEY = 'change_this_to_a_secure_random_key'
    DB_HOST = 'localhost'
    DB_USER = 'root'
    DB_PASSWORD = 'root123'
    DB_NAME = 'levelup_db'
    UPLOAD_FOLDER = 'static/uploads'
```

### 5. Setup MySQL Database
Open your MySQL terminal and run:
```sql
CREATE DATABASE IF NOT EXISTS levelup_db;
USE levelup_db;
```
Then, import the database schema structure from `schema.sql`:
```bash
mysql -u root -p levelup_db < schema.sql
```

### 6. Run the Application
Start the Flask development server:
```bash
python app.py
```
The application will boot up, automatically run all database extensions and seed scripts, and start listening on:
👉 **[http://127.0.0.1:5000/](http://127.0.0.1:5000/)**

---

## 🔑 Default Login Credentials


---

## 🛣️ Roadmap & Future Goals

1.  **Tournament Bracket Generator**: Dynamic visual single and double elimination tournament bracket displays.
2.  **Live Stream Player Integration**: Embed Twitch and YouTube Gaming player panels directly inside tournament detail pages.
3.  **Payment Gateway Integration**: Wire up Stripe or Razorpay APIs to handle real-time premium pricing card checkout transactions.
4.  **Audio Chat Integration**: Fully integrate dynamic voice rooms in chat sections using WebRTC technology.

---

## 📞 Support & Contact

For support, bug reporting, or layout suggestions, reach out via the platform's **Help Desk** or contact our local tech team at:
✉️ **support@levelup-arena.com**
