from langchain_core.messages import HumanMessage, AIMessage, BaseMessage, SystemMessage, ToolMessage
from langchain_groq import ChatGroq
from typing import TypedDict, Annotated, Sequence
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph , START , END
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode
from dotenv import load_dotenv
import os
import requests

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore 

load_dotenv()

llm = ChatGroq(model="llama-3.3-70b-versatile", api_key=os.getenv("llm_apikey"), temperature=0)

llm_apikey = os.getenv("llm_apikey")
open_weather_api_key = os.getenv("open_weather_api_key")
tomtom_trafic_api_key = os.getenv("tomtom_trafic_api_key")
ticktoken_events_api_key = os.getenv("ticktoken_events_api_key")



embedder = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)
vector_store = QdrantVectorStore.from_existing_collection(
    embedding=embedder,
    url="http://localhost:6333",
    collection_name="indore_knowledge"
)
retriever = vector_store.as_retriever(search_kwargs={"k": 3})
print("db connected")


@tool
def get_indore_weather():
    """
    Fetches the latitude and longitude of Indore and then gets its weather 
    using the OpenWeatherMap endpoint.
    """
    geo_url = "http://api.openweathermap.org/geo/1.0/direct"         # for lat long 
    weather_url = "https://api.openweathermap.org/data/2.5/weather"
    

    geo_response = requests.get(geo_url, params={
        "q": "Indore,IN",
        "limit": 3,
        "appid": open_weather_api_key
    })
    geo_response.raise_for_status()
    geo_data = geo_response.json()
    
    if not geo_data:
        return "Location not found."
    
    lat = geo_data[0]["lat"]
    lon = geo_data[0]["lon"]            #latlong of indore
    
    weather_response = requests.get(weather_url, params={
        "lat": lat,
        "lon": lon,
        "appid": open_weather_api_key,
        
    })
    weather_response.raise_for_status()
    weather_data = weather_response.json()
    
    info1 = {
        "city": weather_data.get("name"),
        "current_temp": weather_data["main"]["temp"],
        "temp_range": {
            "min": weather_data["main"]["temp_min"],
            "max": weather_data["main"]["temp_max"]
        },
        "weather_type": weather_data["weather"][0]["main"],
        "description": weather_data["weather"][0]["description"],
        "wind": {
            "speed": weather_data["wind"]["speed"],
            "direction": weather_data["wind"].get("deg", "N/A")
        },
        "humidity": weather_data["main"]["humidity"],
        "pressure": weather_data["main"]["pressure"],
        "visibility": weather_data.get("visibility", "N/A"),
        "cloudiness": weather_data["clouds"]["all"],
        "rain": weather_data.get("rain", {}).get("3h") ,  # test run it, and fix refreing the official docs
        "coordinates": {
            "lat": weather_data["coord"]["lat"],
            "lon": weather_data["coord"]["lon"]
        }
    }
    
    return info1

@tool
def get_indore_traffic():
    """
    gets the traffic conditions of indore from the tomtom api and then tells the traffic conditions.
    it gets the lat and long from the endpoint stored in the geo_url variable.
    """
    geo_url = "http://api.openweathermap.org/geo/1.0/direct"
    traffic_url = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
    
    # Get coords for Indore
    geo_response = requests.get(geo_url, params={
        "q": "Indore,IN",
        "limit": 1,
        "appid": open_weather_api_key
    })
    geo_response.raise_for_status()
    geo_data = geo_response.json()
    
    if not geo_data:
        return "Could not find Indore location."
    
    lat = geo_data[0]["lat"]
    lon = geo_data[0]["lon"]
    
    traffic_response = requests.get(traffic_url, params={
        "key": tomtom_trafic_api_key,
        "point": f"{lat},{lon}"
    })
    traffic_response.raise_for_status()
    traffic_data = traffic_response.json()
    
    if "flowSegmentData" not in traffic_data:       # tom tom docs mein valid field hai that is used to realtime traffic data
        return "No traffic data available."
    
    flow = traffic_data["flowSegmentData"]
    
    current_speed = flow.get("currentSpeed", 0)
    normal_speed = flow.get("freeFlowSpeed", 0)
    
    status = "Normal"
    if current_speed < normal_speed * 0.5:          # speed = 1/2 of normal_speed, so zyda traffic
        status = "Heavy"
    elif current_speed < normal_speed * 0.75:
        status = "Slow"
    
    return {
        "city": "Indore",
        "status": status,
        "current_speed": current_speed,
        "normal_speed": normal_speed,
        "travel_time": flow.get("currentTravelTime"),
        "message": f"Traffic: {status}. Moving at {current_speed} km/h."
    }

@tool
def get_indore_events():
    """
    gets the upcoming events happening in indore using the ticketmaster api.
    returns the event name, venue, and the date of the event.
    """
    events_url = "https://app.ticketmaster.com/discovery/v2/events.json"

    events_response = requests.get(events_url, 
    params={
        "apikey": ticktoken_events_api_key,
        "city": "Indore",
        "countryCode": "IN",
        "size": 5          # 5 events
    })

    events_response.raise_for_status()
    events_data = events_response.json()

    if "_embedded" not in events_data:      # checks if _embedded has indore events
        return "no events found in indore right now"

    events_list = events_data["_embedded"]["events"]

    result = []
    for event in events_list:
        info = {
            "name": event.get("name"),
            "date": event["dates"]["start"].get("localDate", "date not available"),         #if date not there, then "date not available"
        "venue": event["_embedded"]["venues"][0].get("name", "venue not available"),        #"venue not available" if venue not there
        }
        result.append(info)

    return result

@tool
def search_indore_knowledge(query: str):
    """
    searches the indore knowledge base pdf for info about indore.
    things like which areas have heavy traffic, how rain affects roads,
    event venues, rush hours etc. call this along with the other tools
    so the llm can give a better answer using both live data and stored knowledge.
    """
    results = retriever.invoke(query)

    final = "\n\n".join([doc.page_content for doc in results])   #extract the txt then makes chunks, then gives a big string to llm as "final"
    return final


tools = [get_indore_weather, get_indore_traffic, get_indore_events, search_indore_knowledge]

llm = llm.bind_tools(tools)

class AgentState(TypedDict):
    messages :Annotated[Sequence[BaseMessage] , add_messages]

def main(state: AgentState) -> AgentState:
    """
    this is the main node of the graph. it takes the current messages from the state
    and passes them to the llm. the llm then decides whether to call one of the tools
    (weather, traffic or events) or just give a final answer back to the user.
    
    args:
        state (AgentState): the current state of the graph which has all the messages so far
    
    returns:
        AgentState: updated state with the llm response added to the messages list
    """

    #edited system prompt for rag, pehele it recieves data from llm and then rag, fir it combines the result
    system_prompt = SystemMessage(content="""
    you are an assistant who knows everything about indore city.

    if the user says something casual like "hello", "hi", "how are you", "thanks" etc,
    just reply normally like a normal person would. dont call any tools for greetings.

    only call the tools when the user is actually asking about indore, like traffic,
    weather, events, roads etc. in that case call all four tools:

    - get_indore_weather : to check whats the weather like right now
    - get_indore_traffic : to see how fast or slow the traffic is moving
    - get_indore_events : to check if there is any event going on today
    - search_indore_knowledge : to get background knowledge about indore like which 
    areas are usually bad for traffic, how rain affects certain roads etc

    once you have all the data from these tools, give one combined answer.
    dont just dump the raw numbers, explain it like you are telling a friend.
    like if its raining and traffic is slow near vijay nagar, say something like
    "its raining right now and vijay nagar is already a nightmare during evenings, so probably avoid that area"

    always end with what the person should actually do, like avoid a road, leave early, take a different route etc.
    """)

    all_messages = [system_prompt] + list(state["messages"])
    response = llm.invoke(all_messages)

    return {"messages": [response]}


def should_continue(state: AgentState) -> str:
    """Determine if we should continue or end the conversation."""
    
    messages = state["messages"]
    last_message = messages[-1]
    if not last_message.tool_calls: 
        return "end"
    else:
        return "continue"


graph = StateGraph(AgentState)

graph.add_node("main", main)
tool_node = ToolNode(tools=tools)
graph.add_node("tools", tool_node)          #real tool node

graph.set_entry_point("main")
graph.add_conditional_edges(
    "main",
    should_continue,
    {
        #edge : node
        "continue" : "tools",
        "end" : END

    }
)
graph.add_edge("tools", "main")
app = graph.compile()

conversation_history = []

user_input = input("Enter: ")
while user_input != "exit":
    conversation_history.append(HumanMessage(content=user_input))
    result = app.invoke({"messages": conversation_history})
    conversation_history = result["messages"]
    
    print("\nBot:", conversation_history[-1].content)
    
    user_input = input("\nEnter: ")


with open("logging.txt", "w") as file:
    file.write("Your Conversation Log:\n")
    
    for message in conversation_history:
        if isinstance(message, HumanMessage):
            file.write(f"You: {message.content}\n")
        elif isinstance(message, AIMessage):
            file.write(f"AI: {message.content}\n\n")
    file.write("End of Conversation")

print("Conversation saved to logging.txt")
