# Migration SQLite vers PostgreSQL (sans perte)

## Objectif
Migrer les donnees existantes de SQLite vers PostgreSQL de maniere sure.

## Risque de perte de donnees
La perte n'est pas obligatoire, mais elle peut arriver si la migration est faite sans sauvegarde ni verification.
Avec cette procedure, le risque est fortement reduit.

## Prerequis
- PostgreSQL installe et accessible
- Base cible creee (ex: `hospitalcare`)
- Meme code applicatif et memes migrations sur les 2 environnements

## Etapes recommandees
1. Sauvegarde SQLite
   - Copier `db.sqlite3` vers `db.sqlite3.backup-YYYYMMDD`
2. Export JSON depuis SQLite
   - `python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.permission > data.json`
3. Basculer la configuration sur PostgreSQL (variables `.env`)
   - `DB_ENGINE=postgres`
   - `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`
4. Creer le schema PostgreSQL
   - `python manage.py migrate`
5. Importer les donnees
   - `python manage.py loaddata data.json`
6. Verifier
   - `python manage.py check`
   - `python manage.py test`
   - verifier le nombre d'enregistrements critiques (patients, rendez-vous, messages)

## Verification SQL conseillee
- Comparer les comptes entre SQLite et PostgreSQL pour:
  - `patients_patient`
  - `appointments_appointment`
  - `appointments_message`
  - `accounts_profile`

## Retour arriere
Si un probleme est detecte:
- remettre `DB_ENGINE=sqlite3`
- restaurer le fichier `db.sqlite3.backup-YYYYMMDD`

## Recommandations production
- migration realisee en fenetre de maintenance
- sauvegarde PostgreSQL avant go-live
- tests de non-regression apres migration
