# Linux scripts på Raspberry Pi

To scripts, der kører automatisk med systemd timere:

| Script | Lavet af | Hvad det gør | Hvornår |
|---|---|---|---|
| `backup.sh` | Bilal | Krypteret backup af roegfri_db og test af at den kan gendannes | Hver nat kl. 02:30 |
| `helbredstjek.sh` | Sahin | Tjekker at boksen (esp32_2) har sendt livstegn inden for 24 timer | Hver dag kl. 08:00 |

Begge skriver til systemloggen, så resultatet kan ses med `journalctl`.

## Før installation

Koden skal ligge på Pi'en i `~/roegfri`, og databasen skal være oprettet (`python3 -m app.init_db`).

Kopier mappen fra PC'en (kør i `C:\Skole\Roegfri`):

```powershell
scp -r linux_database admin@10.1.30.2:~/roegfri/
```

Gå derefter ind i mappen på Pi'en, sæt tidszonen og stop den gamle backup timer, hvis den findes:

```bash
cd ~/roegfri/linux_database/linux
sudo timedatectl set-timezone Europe/Copenhagen
sudo systemctl disable --now roegfri-backup.timer 2>/dev/null
```

## 1. Backup (Bilal)

```bash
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

```bash
sudo systemctl start rygestop-backup.service
journalctl -u rygestop-backup.service -n 15 --no-pager
sudo ls -l /var/backups/rygestop
```

Forventet: "Starter backup af roegfri_db", "Restore-test OK", "Backup gemt" og "Færdig".

`/etc/rygbackup/backup.pass` er nøglen til backupperne. Den må aldrig i GitHub eller i rapporten.

## 2. Helbredstjek (Sahin)

```bash
sudo useradd --system --user-group --shell /usr/sbin/nologin helbredstjek
sudo -u postgres psql -c "CREATE ROLE helbredstjek LOGIN;"
sudo -u postgres psql -d roegfri_db -c "GRANT SELECT ON enhed_status TO helbredstjek;"
sudo mkdir -p /etc/roegfri
sudo install -m 644 helbredstjek.conf /etc/roegfri/helbredstjek.conf
sudo install -m 755 helbredstjek.sh /usr/local/bin/helbredstjek.sh
sudo cp helbredstjek.service helbredstjek.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now helbredstjek.timer
```

Brugeren `helbredstjek` må kun læse tabellen `enhed_status`. Det er mindst mulige rettigheder.

Test:

```bash
sudo systemctl start helbredstjek.service
journalctl -t roegfri-helbredstjek -n 10 --no-pager
```

Har boksen sendt livstegn inden for 24 timer, står der "esp32_2 OK". Ellers står der en advarsel.

Test af advarslen med testdata:

```bash
sudo -u postgres psql roegfri_db -c "UPDATE enhed_status SET sidst_set = now() - interval '2 days' WHERE enhed = 'esp32_2';"
sudo systemctl start helbredstjek.service
journalctl -t roegfri-helbredstjek -n 10 --no-pager
```

Nu skal der stå "esp32_2 har ikke meldt sig i 48 timer". Næste livstegn fra boksen retter tidspunktet igen.

## Se at timerne kører

```bash
systemctl list-timers rygestop-backup.timer helbredstjek.timer
```

Hvis en rolle eller bruger allerede findes, skriver kommandoen "already exists". Det er ikke en fejl.
