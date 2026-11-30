# Krypteret backup + restore-test (Bilal)

Filer (læg i linux/ i GitHub):
- backup.sh                  -> /opt/rygestop/scripts/backup.sh
- rygestop-backup.service    -> /etc/systemd/system/
- rygestop-backup.timer      -> /etc/systemd/system/

Kør fra mappen med filerne, EFTER at roegfri_db og schema.sql er lavet
og tidszonen er sat (sudo timedatectl set-timezone Europe/Copenhagen).
PostgreSQL skal være version 14 eller nyere (pg_read_all_data).

```
sudo useradd --system --user-group --shell /usr/sbin/nologin rygbackup
sudo mkdir -p /var/backups/rygestop /etc/rygbackup /opt/rygestop/scripts
sudo chown rygbackup:rygbackup /var/backups/rygestop /etc/rygbackup
sudo chmod 700 /var/backups/rygestop /etc/rygbackup
sudo -u postgres psql -c "CREATE ROLE rygbackup LOGIN CREATEDB;" -c "GRANT pg_read_all_data TO rygbackup;"
sudo -u rygbackup bash -c "openssl rand -base64 32 > /etc/rygbackup/backup.pass"
sudo chmod 600 /etc/rygbackup/backup.pass
sudo install -o root -g rygbackup -m 750 backup.sh /opt/rygestop/scripts/backup.sh
sudo cp rygestop-backup.service rygestop-backup.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now rygestop-backup.timer
```

Test:
```
sudo bash -n /opt/rygestop/scripts/backup.sh && echo "syntaks ok"
sudo -u rygbackup /opt/rygestop/scripts/backup.sh
sudo systemctl start rygestop-backup.service
journalctl -u rygestop-backup.service -n 15 --no-pager
systemctl list-timers rygestop-backup.timer
sudo ls -l /var/backups/rygestop
```
Forventet: "Starter backup af roegfri_db", "Restore-test OK", "Backup gemt", "Færdig".

VIGTIGT:
- /etc/rygbackup/backup.pass maa ALDRIG i GitHub eller dokumenter. Lav en ny paa Pi'en
  og gem en kopi et sikkert sted (uden nøglen kan backups ikke åbnes).
- Backup tager hele roegfri_db, saa enhed_status (Sahins tabel) er med.
- Kopi til LAN 2 (10.2.10.5): sæt REMOTE i scriptet, naar netværket er klar (SSH-nøgle + ACL).
