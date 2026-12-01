# Linux scripts på Raspberry Pi

To scripts, der kører automatisk med systemd timere:

| Script | Lavet af | Hvad det gør | Hvornår |
|---|---|---|---|
| `backup.sh` | Bilal | Krypteret backup af roegfri_db og test af at den kan gendannes | Hver nat kl. 02:30 |
| `helbredstjek.sh` | Sahin | Tjekker at boksen (esp32_2) har sendt livstegn inden for 24 timer | Hver dag kl. 08:00 |
| `roegfri.service` | Ramzan | Starter hjemmesiden og API'et med HTTPS | Ved opstart, genstarter ved fejl |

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

## 3. Hjemmesiden som tjeneste

Hjemmesiden starter selv, når Pi'en tænder, og genstarter, hvis den går ned. Den kører som brugeren `admin`, ikke som root.

Appen logger ind i databasen som `roegfri_app`, som kun må læse og skrive data. Brugeren `postgres` får ingen adgangskode, så den kun kan bruges med `sudo -u postgres` direkte på Pi'en.

Kør alle blokke i samme SSH vindue, fordi blok 2 og 3 bruger samme kodeord.

Blok 1: stop den manuelle server
```bash
sudo fuser -k 5000/tcp
```

Blok 2: databasebruger til appen og fjern det svage kodeord
```bash
NYT=$(openssl rand -hex 24)
sudo -u postgres psql -c "CREATE ROLE roegfri_app LOGIN PASSWORD '$NYT';"
sudo -u postgres psql -d roegfri_db \
  -c "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO roegfri_app;" \
  -c "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO roegfri_app;" \
  -c "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO roegfri_app;" \
  -c "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO roegfri_app;"
sudo -u postgres psql -c "ALTER ROLE postgres PASSWORD NULL;"
```

Blok 3: hemmelighederne i en fil, som kun root kan læse
```bash
printf 'DB_USER=roegfri_app\nDB_PASSWORD=%s\nSECRET_KEY=%s\n' "$NYT" "$(openssl rand -hex 32)" | sudo tee /etc/roegfri/roegfri.env >/dev/null
sudo chmod 600 /etc/roegfri/roegfri.env
sudo chown root:root /etc/roegfri/roegfri.env
unset NYT
```

Blok 4: installer og start tjenesten
```bash
cd ~/roegfri/linux_database/linux
sed -i 's/\r$//' roegfri.service
sudo cp roegfri.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now roegfri.service
sleep 3
systemctl status roegfri.service --no-pager
```

Test:
```bash
journalctl -u roegfri.service -n 10 --no-pager
curl -sk https://127.0.0.1:5000 | head -5
sudo ls -l /etc/roegfri/roegfri.env
```

Forventet: `active (running)`, "Kører med HTTPS" i loggen, HTML fra login siden og `-rw------- 1 root root` på filen. Genstart Pi'en med `sudo reboot` og tjek, at siden kommer op af sig selv.

Kør et script med samme hemmeligheder, fx et nyt token til boks1:
```bash
cd ~/roegfri
set -a; source <(sudo cat /etc/roegfri/roegfri.env); set +a
python3 -m app.opret_enhed boks1 ramzan
```

Ændringer i tabellerne (`python3 -m app.init_db`) kræver `postgres`. Giv den et midlertidigt kodeord, kør scriptet og fjern kodeordet igen med `ALTER ROLE postgres PASSWORD NULL;`.

Styr tjenesten:
```bash
sudo systemctl restart roegfri.service
sudo systemctl stop roegfri.service
journalctl -u roegfri.service -f
```

## Se at alt kører

```bash
systemctl list-timers rygestop-backup.timer helbredstjek.timer
systemctl is-enabled roegfri.service
```

Hvis en rolle eller bruger allerede findes, skriver kommandoen "already exists". Det er ikke en fejl.
