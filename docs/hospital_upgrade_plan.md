# Plan concret - Evolution vers une vraie application hospitaliere

## P0 (1 a 2 semaines) - Fiabilite et securite
- Corriger tous les liens et namespaces d'URL
- Imposer POST pour actions sensibles (ex: marquage urgent)
- Ajouter expiration des tokens de mot de passe
- Ajouter audit minimal des acces/actions sensibles
- Ajouter validations rendez-vous (date future + anti-chevauchement)
- Ajouter tests automatises critiques

## P1 (2 a 6 semaines) - Metier clinique essentiel
- Structurer davantage le dossier medical:
  - diagnostics
  - prescriptions
  - comptes-rendus de consultation
  - constantes vitales
- Ajouter workflow de consultation:
  - check-in
  - consultation
  - cloture
- Ajouter gestion des disponibilites medecins (plages horaires)
- Ajouter historique des changements des donnees cliniques

## P2 (6 a 12 semaines) - Niveau production hospitalier
- API mobile (DRF + auth token/JWT + permissions fines)
- Interoperabilite (FHIR/HL7) selon besoins
- Journalisation centralisee et supervision (Sentry, metrics)
- Conformite RGPD/HIPAA-like:
  - retention
  - consentement
  - journal d'acces patient
  - chiffrement au repos et en transit
- Haute disponibilite et sauvegardes automatisees

## KPI de pilotage
- taux de tests > 70% sur flux critiques
- 0 action sensible modifiable en GET
- 100% des changements sensibles traces dans audit
- 0 conflit de rendez-vous accepte en production
