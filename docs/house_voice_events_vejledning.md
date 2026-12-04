# House Voice — Events (vejledning)

Denne vejledning handler om events. Den er ikke en del af integrationskontrakten. For briefing og integrationer, se `house_voice_api.md`.

## Briefing og events er to forskellige spor

| | Briefing | Events |
|---|---|---|
| Hvem skriver teksten? | Integrationen, pr. besked | Brugeren, i House Voice |
| Hvordan udløses det? | Integrationen kalder `house_voice.push_briefing` | En automatisering eller bruger kalder `house_voice.say` med et event-ID |
| Hvilken kontrakt gælder? | `house_voice_api.md` | Denne vejledning |
| Højtalere | Fra den globale liste, valgt af integrationen | Fra den globale liste, valgt i eventet |

Begge spor bruger den samme højtalerliste og samme regler for stille tid og fravær.

## Services

| Service | Hvad den gør |
|---|---|
| `house_voice.say` | Afspiller et gemt event med sit ID. |
| `house_voice.test_event` | Afspiller et event med det samme, uden spam-filter. Bruges til test. |
| `house_voice.acknowledge` | Stopper gentagelser af et event, der er sat til at gentages, til det er kvitteret. |
| `house_voice.say_text` | Afspiller en ad hoc-tekst uden at gemme den. Højtalerne skal stå på listen. |
| `house_voice.add_event` | Opretter eller opdaterer et event. Brugerens tekst. |
| `house_voice.delete_event` | Sletter et event. |
| `house_voice.test_sensor` | Afspiller et sensors `hv_text`. Beslut om den skal blive. |

Integrationer må udløse events med ID, men de må ikke skrive eventets tekst.

## Højtalere

- Events bruger den globale højtalerliste, som brugeren vælger i House Voice-indstillingerne.
- En gruppe (`group:<navn>`) udvides til sine medlemmer. Medlemmerne skal også stå på listen.
- Et event, der peger på en højtaler, der ikke står på listen, spilles ikke.
  - Det logges.
  - Der oprettes et repair issue `event_speaker_missing_<event_id>`, der viser højtalerne.
  - Issuet fjernes, når eventet spiller med gyldige højtalere.
- Ingen ting ændres automatisk. Brugeren vælger højtalerne i listen eller retter eventet.
- `say_text` med en højtaler, der ikke står på listen, giver fejlen `speaker_not_listed`.

## Aktivitet og dry run

- Hvert event, der spilles, tælles i aktivitetsloggen. Sensoren `sensor.house_voice_today` viser antal briefinger og events i dag, med tidspunkt og kilde.
- Loggen gemmes i Home Assistants lager, så den overlever genstart. Den nulstilles hver måned.
- Dry run-tilstanden på integrationssiden gælder ikke events. Events spilles også, når den er tændt.

## Stille tid og spam-filter

- Events følger stille tid, undtagen events med prioritet `critical`.
- Et event kan ikke spilles igen inden for spam-filterets tid, undtagen med `test_event`.

## Åbne punkter

- Skal `test_sensor` med?
- Repair issue for events: skal det vises i HA's reparationspanel, eller er logningen nok?
