#!/bin/bash
# Run on the EC2 instance from the repo folder: bash setup_ec2.sh
set -e

APP_DIR=/var/www/flaskapp

sudo apt-get update
sudo apt-get install -y apache2 libapache2-mod-wsgi-py3 python3-pip python3-flask sqlite3
sqlite3 --version
chmod 755 /home/ubuntu

sudo mkdir -p $APP_DIR/uploads
sudo cp -r flaskapp.py flaskapp.wsgi templates static $APP_DIR/
if [ ! -s $APP_DIR/secret_key ]; then
  python3 -c "import secrets; print(secrets.token_hex(32))" | sudo tee $APP_DIR/secret_key > /dev/null
fi
sudo chown -R www-data:www-data $APP_DIR
sudo chmod 600 $APP_DIR/secret_key

sudo tee /etc/apache2/sites-available/flaskapp.conf > /dev/null <<'EOF'
<VirtualHost *:80>
    WSGIDaemonProcess flaskapp user=www-data group=www-data threads=5 python-path=/var/www/flaskapp
    WSGIProcessGroup flaskapp
    WSGIApplicationGroup %{GLOBAL}
    WSGIScriptAlias / /var/www/flaskapp/flaskapp.wsgi

    <Directory /var/www/flaskapp>
        Require all granted
    </Directory>

    Alias /static /var/www/flaskapp/static

    ErrorLog ${APACHE_LOG_DIR}/error.log
    CustomLog ${APACHE_LOG_DIR}/access.log combined
</VirtualHost>
EOF

sudo a2enmod wsgi
sudo a2dissite 000-default || true
sudo a2ensite flaskapp
sudo systemctl restart apache2

cd $APP_DIR && sudo -u www-data python3 -c "import flaskapp"
sqlite3 $APP_DIR/users.db ".schema users"
sudo tail /var/log/apache2/error.log
