# 📊 Daily Report Manager

A simple, powerful web app for collecting and managing daily employee reports. Runs anywhere with one-click Railway deployment!

## ✨ Features

✅ **Easy Report Submission** - Employees submit reports via simple web form  
✅ **Search & Filter** - Find reports by employee, department, or date  
✅ **Export to CSV** - Download all reports for analysis  
✅ **Department Support** - Different departments can have different report formats  
✅ **24/7 Availability** - Always accessible on Railway cloud  
✅ **Mobile Friendly** - Works on phones, tablets, and desktop  
✅ **Database Backup** - Easy to backup and export data  

## 🚀 Quick Start (Local Development)

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### 1. Clone or Download
```bash
cd report-app
```

### 2. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run Locally
```bash
python app.py
```

Visit: **http://localhost:5000**

## 🌐 Deploy to Railway (5 Minutes)

### Step 1: Create Railway Account
1. Go to [railway.app](https://railway.app)
2. Click "Sign up"
3. Use your email or GitHub account

### Step 2: Create New Project
1. Click "New Project"
2. Click "Deploy from GitHub"
3. Grant Railway access to your GitHub

### Step 3: Connect Repository
1. Fork this repository (or push to your own GitHub)
2. Select the repository from the Railway interface
3. Select the branch (usually `main`)

### Step 4: Configure
Railway will auto-detect it's a Python app. You can customize:

**Environment Variables:**
- `FLASK_ENV`: Set to `production`
- Leave `DATABASE_URL` as default (Railway provides it)

### Step 5: Deploy
1. Click "Deploy"
2. Wait 2-3 minutes
3. Visit your live URL (Railway will show it)

**Your app is now LIVE! 🎉**

Share the link with employees: `https://your-app.railway.app`

---

## 📱 How to Use

### For Employees (Submitting Reports)

1. **Go to Dashboard**
   - Click the app link
   - You see the home page with quick actions

2. **Submit a Report**
   - Click "+ Submit Report"
   - Fill in:
     - Your name
     - Department
     - Your daily report (what you did, what you're working on, blockers)
   - Click "Submit Report"

3. **Tips for Good Reports**
   - Be specific about accomplishments
   - Mention any blockers
   - Include metrics/results
   - List next day's work

### For Managers (Viewing & Analyzing)

1. **View All Reports**
   - Click "View Reports"
   - See all submitted reports

2. **Filter & Search**
   - By Department
   - By Employee Name
   - By Date

3. **View Details**
   - Click "View" on any report
   - See full content
   - Copy report text
   - Delete if needed

4. **Export Data**
   - Click "📥 Export CSV"
   - Open in Excel for analysis
   - Create charts and summaries

---

## 🔧 Customization

### Add New Departments

Edit [app.py](app.py) line ~50:

```python
departments = [d[0] for d in departments] if departments else ['Sales', 'IT', 'HR', 'Operations', 'Your Department']
```

Add your departments to the list!

### Change Report Fields

Edit [app.py](app.py) and [templates/submit.html](templates/submit.html) to add:
- Status field
- Priority
- Time spent
- Project name
- Team member
- etc.

### Customize Branding

Edit [templates/base.html](templates/base.html):
- Change logo text
- Change colors in [static/style.css](static/style.css)
- Modify navigation links

---

## 📦 Project Structure

```
report-app/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── Procfile              # Railway deployment config
├── .env                  # Local environment variables
├── .gitignore           # Git ignore file
├── templates/           # HTML templates
│   ├── base.html       # Base template (navbar, etc)
│   ├── index.html      # Dashboard
│   ├── submit.html     # Submit report form
│   ├── view.html       # View/search reports
│   └── single_report.html
├── static/              # CSS, JavaScript
│   ├── style.css       # All styling
│   └── script.js       # Client-side scripts
└── reports.db          # SQLite database (created on first run)
```

---

## 🐛 Troubleshooting

### App won't start locally
```bash
# Make sure you're in virtual environment
python -m pip install -r requirements.txt
python app.py
```

### Database issues
```bash
# Delete the old database and restart
rm reports.db
python app.py
```

### Railway deployment fails
1. Check your GitHub repo has all files
2. Check `Procfile` exists
3. Check `requirements.txt` has Flask and dependencies
4. Check Railway logs (Dashboard → View Logs)

### Can't access from other devices
- Make sure Railway deployment is public
- Check the Railway URL from your dashboard
- Share the full URL with employees

---

## 🔐 Security Tips

For production use:
1. Change Flask `debug=False` in [app.py](app.py)
2. Add authentication if sharing with many users
3. Regular database backups
4. Use strong passwords if adding user accounts

---

## 💾 Backup Your Data

### From Railway Dashboard
1. Go to your Railway project
2. Download the database
3. Save locally

### Export to CSV
- Click "Export CSV" anytime
- Opens in Excel/Google Sheets

---

## 📧 Support

Need help?
1. Check the [Troubleshooting](#-troubleshooting) section
2. Visit [railway.app/docs](https://railway.app/docs)
3. Check Flask documentation

---

## 📝 License

Free to use and modify for your organization.

---

## Next Steps

1. ✅ Deploy to Railway
2. ✅ Test with a few employees
3. ✅ Share the link with your team
4. ✅ Set a daily submission routine
5. ✅ Export and review reports weekly

**Happy reporting! 📊✨**
