# Indore City Bot

A simple terminal chatbot for Indore city. It can answer questions about weather, traffic, and events using live APIs.

## Branch Difference

| Branch | What it does |
| --- | --- |
| `without_rag` | Uses only live APIs for weather, traffic, and events. |
| `with_rag` | Uses live APIs plus a PDF-based Qdrant knowledge base. |

## Setup

```bash
git clone https://github.com/Kartikiscalm/indore_city_bot.git
cd indore_city_bot
python -m venv .venv
source .venv/bin/activate
pip install -r req.txt
```

Create a `.env` file:

```env
llm_apikey=your_groq_api_key
open_weather_api_key=your_openweather_api_key
tomtom_trafic_api_key=your_tomtom_api_key
ticktoken_events_api_key=your_ticketmaster_api_key
```

## Run

```bash
python main.py
```

Example:

```text
Enter: how is the weather and traffic in indore

Bot: The bot returns live weather, traffic, and event information for Indore.

Enter: exit
Conversation saved to logging.txt
```

## Note

Type `exit` to stop the chatbot.

For a better understanding of the RAG-based version, check out the `with_rag` branch:

```bash
git checkout with_rag
```
