# Techno Glazing Ltd website and CMS

Django website with a content dashboard at `/dashboard/`. The public design is the original one:
`static/styles.css` is unchanged and `static/app.js` now reads its content from the database.

## Run it on your computer

```bash
python -m venv venv
venv\Scripts\activate            # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_site       # loads the original text and pictures, creates the roles
python manage.py createsuperuser # your Super Admin login
python manage.py runserver
```

Website: http://127.0.0.1:8000/ · Dashboard: http://127.0.0.1:8000/dashboard/

`manage.py` turns debug mode on for local commands. A web server (Gunicorn) never does.

## Logins and roles

`createsuperuser` makes the first Super Admin. Add other people under **User Management**.

| Role | Can open |
|---|---|
| Super Admin | Everything, including users and General Settings |
| Admin | Content, Company Settings, enquiries |
| Content Manager | Website content only |

Five wrong passwords lock that username (from that address) for 15 minutes.
Forgotten password: `python manage.py changepassword <username>`.

## Where to change things

| To change | Dashboard screen |
|---|---|
| Name, logos, colours, phone, email, social links | Company Settings |
| Hero captions and their film frames | Homepage Builder → Hero captions |
| Homepage sections, door cards, promise band | Homepage Builder → Sections |
| Projects and galleries | Projects |
| Residential / Commercial headings, banner, gallery, call to action, shutter | Residential / Commercial → Page |
| Cards on the Commercial page | Commercial → Categories ("Show as a card") |
| Service lists (and the form's drop-down) | Services |
| About text, fact rows, steps, materials, team | About Us |
| Form fields and success message | Contact Us → Page |
| Menu and footer | Navigation & Footer |
| Page titles and sharing text | SEO Settings |
| Public web address, search engine indexing, form limit | General Settings |

Good to know:

- **Renaming the company:** the logo wordmark is a picture. Upload a new one, or untick
  "Show the wordmark image" to show the name as text. Sentences that mention the old name
  (hero captions, About text, SEO titles) are ordinary content and are edited where they live.
- **Empty means hidden.** Optional sections appear only once they have content.
- **Enquiries are saved, not emailed.** Check Contact Us → Enquiries.
- The contact form has optional Email and Subject fields; untick them on Contact Us → Page
  to get the original four-field form.
- The hero section always comes first on the homepage.
- "Concept visuals" projects are the three original pictures. Replace or delete them when real
  project photos are available.

## Pictures

JPG, PNG, WebP and plain SVG up to 10 MB; MP4/WebM up to 50 MB. Originals are stored unchanged;
large pictures also get 1920px and 640px WebP copies. A file in use cannot be deleted.

The 4K film in `assets/film/` is served as it is and is never written by the dashboard.
`assets/techno_4k_frames_webp/` is not used by the website and is not published.

## Tests

```bash
python manage.py test
```

## Deploy to Ubuntu (Nginx + Gunicorn + MySQL)

```bash
sudo apt install python3-venv python3-dev build-essential pkg-config libmysqlclient-dev mysql-server nginx
sudo mysql -e "CREATE DATABASE techno CHARACTER SET utf8mb4; CREATE USER 'techno'@'localhost' IDENTIFIED BY '<password>'; GRANT ALL ON techno.* TO 'techno'@'localhost';"
sudo mkdir -p /srv/techno-glazing      # copy the project here
cd /srv/techno-glazing
python3 -m venv venv && venv/bin/pip install -r requirements-prod.txt
sudo cp .env.example /etc/techno-glazing.env && sudo chmod 600 /etc/techno-glazing.env   # then fill it in
set -a; . <(sudo cat /etc/techno-glazing.env); set +a
venv/bin/python manage.py migrate
venv/bin/python manage.py seed_site
venv/bin/python manage.py collectstatic --noinput
venv/bin/python manage.py createsuperuser
sudo mkdir -p media .cache && sudo chown -R www-data:www-data media .cache
sudo cp deploy/techno-glazing.service /etc/systemd/system/ && sudo systemctl enable --now techno-glazing
sudo cp deploy/nginx.conf /etc/nginx/sites-available/techno-glazing
sudo ln -s /etc/nginx/sites-available/techno-glazing /etc/nginx/sites-enabled/ && sudo nginx -t && sudo systemctl reload nginx
```

Then add HTTPS (`certbot --nginx`), set **General Settings → Website address**, and run
`venv/bin/python manage.py check --deploy` with the same environment loaded.

**Backups:** the MySQL database and the `media/` folder. Both are needed.
