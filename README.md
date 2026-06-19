# Indore City Bot

Indore City Bot is a command-line AI assistant for Indore city queries. The repository has two branches: `without_rag` for live API-based answers and `with_rag` for live API answers enhanced with a local PDF knowledge base.

## Branch Comparison

| Area | `without_rag` | `with_rag` |
| --- | --- | --- |
| Main purpose | Answers using live weather, traffic, and event APIs. | Answers using live APIs plus stored Indore knowledge from a PDF. |
| Knowledge source | Groq LLM and API responses only. | Groq LLM, API responses, and Qdrant vector search. |
| Tools used | Weather, traffic, events. | Weather, traffic, events, PDF knowledge search. |
| Extra files | `main.py`, `req.txt`, `logging.txt`. | Adds `rag.py`, `indore_knowledge_1.pdf`, and `qdrant_storage/`. |
| Setup complexity | Lower; no vector database required. | Higher; requires Qdrant and RAG indexing. |
| Output quality | Good for current live data. | Better for contextual answers such as routes, rush hours, rain impact, and known traffic-prone areas. |

## Requirements

- Python 3.10+
- API keys for Groq, OpenWeatherMap, TomTom, and Ticketmaster
- Docker, only for the `with_rag` branch

Create a `.env` file in the project root:

```env
llm_apikey=your_groq_api_key
open_weather_api_key=your_openweather_api_key
tomtom_trafic_api_key=your_tomtom_api_key
ticktoken_events_api_key=your_ticketmaster_api_key
```

## Installation

```bash
git clone https://github.com/Kartikiscalm/indore_city_bot.git
cd indore_city_bot

python -m venv .venv
source .venv/bin/activate
pip install -r req.txt
```

For the `with_rag` branch, install the RAG dependencies if they are not already installed:

```bash
pip install langchain-huggingface langchain-qdrant qdrant-client pypdf sentence-transformers
```

## Run `without_rag`

```bash
git checkout without_rag
source .venv/bin/activate
python main.py
```

Expected terminal output:

```text
Enter: how is the weather and traffic in indore

Bot: The current weather and traffic details for Indore are fetched from live APIs and returned as a clear response.

Enter: exit
Conversation saved to logging.txt
```

## Run `with_rag`

```bash
git checkout with_rag
source .venv/bin/activate
```

Start Qdrant:

```bash
docker run -p 6333:6333 -v "$(pwd)/qdrant_storage:/qdrant/storage" qdrant/qdrant
```

In a new terminal, build the knowledge base:

```bash
source .venv/bin/activate
python rag.py
```

Expected indexing output:

```text
no of pages = <number>
total chunks = <number>
embedder loaded
collection created
chunks made and stored in db
```

Run the chatbot:

```bash
python main.py
```

Expected terminal output:

```text
db connected
Enter: how is the weather and traffic in indore

Bot: The bot combines live weather, traffic, events, and local Indore knowledge to provide a practical answer with route or timing suggestions.

Enter: exit
Conversation saved to logging.txt
```

## Notes

- Use `without_rag` for a simpler live-data chatbot.
- Use `with_rag` for more contextual answers backed by local Indore knowledge.
- Type `exit` to stop the chatbot.
- Live results depend on valid API keys and external API availability.
