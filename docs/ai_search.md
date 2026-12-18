# AI zoeken in InvenTree

De plugin voegt **AI Search** toe aan het InvenTree-menu voor gebruikers die onderdelen mogen bekijken. De resultaten tonen actieve onderdelen met hun artikelnummer, voorraad en een link naar het tabblad **Details**. Een exact `VIVES-`-nummer gaat rechtstreeks naar InvenTree. Bij een gewone zoekvraag combineert de plugin de oorspronkelijke zoekopdracht met maximaal vijf zoektermen van Qwen. Qwen ontvangt alleen de zoekvraag. InvenTree bepaalt welke onderdelen de gebruiker kan zien.

## Inschakelen op de Ubuntu-VM

Gebruik vanuit de projectmap de bestaande Compose-bestanden met `deploy/compose.ai-search.yml` erbij. Voor de basisstack is het commando:

```bash
docker compose -f docker-compose.yml -f deploy/compose.ai-search.yml up -d inventree-server inventree-worker
```

Schakel in **Settings → Plugins** de URL-, interface- en navigatie-integratie in en activeer **VIVES AI Search**. Herlaad de InvenTree-pagina. Als de plugin wel geladen is maar het script ontbreekt, verzamel dan de statische bestanden met `docker compose exec inventree-server invoke static`. Neem de Compose-uitbreiding ook op in volgende deployments.

## Qwen aansluiten

Zet op de VM de volgende variabelen in de bestaande `.env` en voer hetzelfde Compose-commando opnieuw uit:

```dotenv
VIVES_QWEN_BASE_URL=https://qwen.school.example/v1
VIVES_QWEN_MODEL=exacte-model-id
VIVES_QWEN_API_KEY=
```

Gebruik de basis-URL van de OpenAI-compatibele API en vul de sleutel rechtstreeks op de VM in. De plugin voegt `/chat/completions` toe aan de basis-URL. De sleutel is alleen nodig om Qwen te gebruiken. Bij ontbrekende configuratie of een storing blijft de normale onderdelenzoekfunctie beschikbaar op dezelfde pagina.

Controleer na activatie met een bekend `VIVES-`-nummer of de onderdelen en hun links verschijnen. Probeer daarna een zoekvraag in gewone taal, zoals “iets om een motor aan te sturen”, om de koppeling met Qwen te testen. De zoekopdracht gebruikt InvenTree-tekstvelden. Vergelijk bij een technische specificatie de resultaten met de parameters op de onderdeelpagina.
