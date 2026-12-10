# Lokale AI

Chat met een AI-model dat op je eigen computer draait, op je Radeon RX 7900 XTX.
Gesprekken blijven op je computer. Na de installatie werkt alles zonder internet
(alleen zoeken op internet heeft natuurlijk internet nodig).

## Installeren (eenmalig, met internet)

Open een terminal in deze map en typ:

    bash installeer.sh

Dit installeert de AMD-firmware, Ollama (de ROCm-versie voor je videokaart) en downloadt het model
`Huihui-Qwen3.8-27B-abliterated` (Q4_K_M, 16,6 GB). Vraagt het script om te herstarten, doe dat dan.

## Starten

Klik op **Lokale AI** in je menu of op je bureaublad, of typ in deze map `./start.sh`.
De chatpagina opent vanzelf in je browser (http://127.0.0.1:3210). Laat het terminalvenster open.

## Wat kan het?

- **Chatten**: typ je vraag, Enter = versturen.
- **📁 Map toewijzen**: het model kan in die map bestanden bekijken, lezen, schrijven en
  commando's uitvoeren. Voor schrijven en uitvoeren vraagt het eerst toestemming
  (uit te zetten in Instellingen, of per gesprek met "Altijd toestaan").
  Buiten de gekozen map kan het niet met bestandsacties komen. Een commando kan in principe wel overal
  op je computer iets doen, dus lees goed wat je toestaat.
- **🌐 Internet**: het model zoekt zelf op internet (DuckDuckGo) als het iets niet weet of als zijn
  kennis verouderd kan zijn, en kan webpagina's lezen. Klik om aan/uit te zetten.
- **🧠 Geheugen**: nieuwe dingen die het online vindt, kan het onthouden in `geheugen.md`.
  Dat krijgt het bij elk volgend gesprek mee. Bekijken, aanpassen of wissen kan via Instellingen.
- **🚀 Zelfstandig**: het model werkt door tot de taak af is, zonder telkens toestemming te vragen.
  Het stelt alleen een vraag als het echt vastloopt. Bij riskante commando's (zoals `rm`, `sudo`,
  formatteren, `git push`) vraagt het toch even.
- **Geheugenmeter** (rechtsboven): laat zien hoe vol het gespreksgeheugen is. Bij 75% vat het model
  het oudere deel van het gesprek automatisch samen. Klik op de meter om zelf samen te vatten.
- **📎 Bijlagen**: sleep bestanden in de chat, klik op de paperclip of plak een screenshot (Ctrl+V).
  Tekstbestanden (code, logs) gaan als tekst mee; afbeeldingen alleen als het model ze kan bekijken.
- **Modellen**: in Instellingen kun je andere modellen downloaden (naam van ollama.com of een
  Hugging Face-link) en verwijderen.

## Controleren of de videokaart gebruikt wordt

Stel een vraag en typ dan in een terminal: `ollama ps`. Daar moet **100% GPU** staan.
Staat er CPU? Herstart de computer (na de firmware-installatie) en controleer met `groups` of je in
de groepen `render` en `video` zit.

## Problemen

- **"Ollama draait niet"**: start opnieuw via het icoon, of typ `sudo systemctl restart ollama`.
- **Het model is traag of het geheugen loopt vol**: zet in Instellingen het gespreksgeheugen op "Normaal (8K)".
- **Zoeken op internet werkt niet**: typ in deze map `python3 server.py --test-zoeken ps5 firmware`.
  Je ziet dan per zoekmachine (DuckDuckGo, Mojeek, Bing) of het lukt.
- **Logboek van Ollama**: `journalctl -u ollama -e`
