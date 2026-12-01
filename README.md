# Project 2: AWS

Flask and SQLite3 web app running on an AWS EC2 Ubuntu 24.04 instance with Apache and mod_wsgi.

Live site: http://ec2-3-89-97-189.compute-1.amazonaws.com

## Features

- Register with username, password, first name, last name, email and address
- Upload a text file (Limerick (1).txt) with the same form
- After registering, a page shows the details, the file's word count and download buttons
- Log in again with username and password to see the same info
- Data is stored in a SQLite3 table called `users`

## Files

- `flaskapp.py` Flask app
- `flaskapp.wsgi` mod_wsgi entry point
- `templates/` HTML pages
- `static/style.css` styles
- `setup_ec2.sh` setup script for EC2

## Deploy

1. Launch an Ubuntu Server 24.04 LTS instance with HTTP (80) and SSH (22) open.
2. SSH in, clone this repo and run:

```
cd Project-2-AWS
bash setup_ec2.sh
```

3. Open the instance's public DNS in a browser.
