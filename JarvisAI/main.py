from Frontend.GUI import (
    GraphicalUserInterface,
    SetAssistantStatus,
    ShowTextToScreen,
    TempDirectoryPath,
    SetMicrophoneStatus,
    AnswerModifier,
    QueryModifier,
    GetMicrophoneStatus,
    GetAssistantStatus,
)
from Backend.Model import FirstLayerDMM
from Backend.RealtimeSearchEngine import RealtimeSearchEngine
from Backend.Automation import Automation
from Backend.SpeechToText import SpeechRecognition
from Backend.Chatbot import ChatBot
from Backend.TextToSpeech import TextToSpeech
from dotenv import dotenv_values
from asyncio import run
from time import sleep
import subprocess
import threading
import json
import os

# Load environment variables
env_vars = dotenv_values(".env")
Username = env_vars.get("Username", "User")
Assistantname = env_vars.get("Assistantname", "Assistant")

DefaultMessage = f""" {Username}: Hello {Assistantname}, How are you?
{Assistantname}: Welcome {Username}. I am doing well. How may I help you? """

functions = ["open", "close", "play", "system", "content", "google search", "youtube search"]
subprocess_list = []

# Ensure a default chat log exists if no chats are logged
def ShowDefaultChatIfNoChats():
    try:
        with open(r'Data\ChatLog.json', "r", encoding='utf-8') as file:
            if len(file.read()) < 5:
                with open(TempDirectoryPath('Database.data'), 'w', encoding='utf-8') as temp_file:
                    temp_file.write("")
                with open(TempDirectoryPath('Responses.data'), 'w', encoding='utf-8') as response_file:
                    response_file.write(DefaultMessage)
    except FileNotFoundError:
        print("ChatLog.json file not found. Creating default response.")
        os.makedirs("Data", exist_ok=True)
        with open(r'Data\ChatLog.json', "w", encoding='utf-8') as file:
            file.write("[]")
        with open(TempDirectoryPath('Responses.data'), 'w', encoding='utf-8') as response_file:
            response_file.write(DefaultMessage)

# Read chat log from JSON
def ReadChatLogJson():
    try:
        with open(r'Data\ChatLog.json', 'r', encoding='utf-8') as file:
            chatlog_data = json.load(file)
        return chatlog_data
    except FileNotFoundError:
        print("ChatLog.json not found.")
        return []

# Integrate chat logs into a readable format
def ChatLogIntegration():
    json_data = ReadChatLogJson()
    formatted_chatlog = ""
    for entry in json_data:
        if entry["role"] == "user":
            formatted_chatlog += f"{Username}: {entry['content']}\n"
        elif entry["role"] == "assistant":
            formatted_chatlog += f"{Assistantname}: {entry['content']}\n"

    # Ensure the Temp directory exists
    temp_dir_path = TempDirectoryPath('')
    if not os.path.exists(temp_dir_path):
        os.makedirs(temp_dir_path)

    with open(TempDirectoryPath('Database.data'), 'w', encoding='utf-8') as file:
        file.write(AnswerModifier(formatted_chatlog))

# Display the chat on the GUI
def ShowChatOnGUI():
    try:
        with open(TempDirectoryPath('Database.data'), 'r', encoding='utf-8') as file:
            data = file.read()
        if len(str(data)) > 0:
            with open(TempDirectoryPath('Responses.data'), 'w', encoding='utf-8') as response_file:
                response_file.write(data)
    except FileNotFoundError:
        print("Database.data file not found.")

# Initial execution setup
def InitialExecution():
    SetMicrophoneStatus("False")
    ShowTextToScreen("")
    ShowDefaultChatIfNoChats()
    ChatLogIntegration()
    ShowChatOnGUI()

# Main execution logic
def MainExecution():
    try:
        TaskExecution = False
        ImageExecution = False
        ImageGenerationQuery = ""

        SetAssistantStatus("Listening...")
        Query = SpeechRecognition()
        print(f"Query received: {Query}")  # Debug print
        ShowTextToScreen(f"{Username}: {Query}")
        SetAssistantStatus("Thinking...")
        Decision = FirstLayerDMM(Query)

        print(f"\nDecision: {Decision}\n")

        G = any([i for i in Decision if i.startswith("general")])
        R = any([i for i in Decision if i.startswith("realtime")])

        Merged_query = " and ".join(
            [" ".join(i.split()[1:]) for i in Decision if i.startswith("general") or i.startswith("realtime")]
        )

        # Handle image generation
        for queries in Decision:
            if "generate" in queries:
                ImageGenerationQuery = str(queries)
                ImageExecution = True
                print(f"Image generation triggered: {ImageGenerationQuery}")  # Debug print

        # Handle automation tasks (opening apps)
        for queries in Decision:
            if not TaskExecution:
                if any(queries.startswith(func) for func in functions):
                    print(f"Automation triggered for: {queries}")  # Debug print
                    try:
                        # Use asyncio.run() to execute the async Automation function
                        result = run(Automation(list(Decision)))
                        print(f"Automation result: {result}")  # Debug print
                        TaskExecution = True
                    except Exception as e:
                        print(f"Error in Automation: {e}")

        # Handle image generation subprocess
        if ImageExecution:
            try:
                # Ensure the Frontend/Files directory exists
                os.makedirs(r'Frontend\Files', exist_ok=True)
                
                with open(r'Frontend\Files\ImageGeneration.data', "w") as file:
                    file.write(f"{ImageGenerationQuery},True")
                
                print("Starting ImageGeneration.py subprocess...")  # Debug print
                
                # Check if the file exists before running
                if os.path.exists(r"Backend\ImageGeneration.py"):
                    p1 = subprocess.Popen(
                        ['python', r"Backend\ImageGeneration.py"],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        stdin=subprocess.PIPE,
                        shell=False,
                    )
                    subprocess_list.append(p1)
                    print("ImageGeneration.py subprocess started successfully")  # Debug print
                else:
                    print("Error: Backend\\ImageGeneration.py not found")
            except Exception as e:
                print(f"Error starting ImageGeneration.py: {e}")

        # Handle realtime search
        if G and R or R:
            SetAssistantStatus("Searching...")
            try:
                Answer = RealtimeSearchEngine(QueryModifier(Merged_query))
                ShowTextToScreen(f"{Assistantname}: {Answer}")
                SetAssistantStatus("Answering...")
                TextToSpeech(Answer)
                return True
            except Exception as e:
                print(f"Error in RealtimeSearchEngine: {e}")
        else:
            # Handle individual queries
            for queries in Decision:
                if "general" in queries:
                    SetAssistantStatus("Thinking...")
                    QueryFinal = queries.replace("general", "")
                    try:
                        Answer = ChatBot(QueryModifier(QueryFinal))
                        ShowTextToScreen(f"{Assistantname}: {Answer}")
                        SetAssistantStatus("Answering...")
                        TextToSpeech(Answer)
                        return True
                    except Exception as e:
                        print(f"Error in ChatBot: {e}")
                elif "realtime" in queries:
                    SetAssistantStatus("Searching...")
                    QueryFinal = queries.replace("realtime", "")
                    try:
                        Answer = RealtimeSearchEngine(QueryModifier(QueryFinal))
                        ShowTextToScreen(f"{Assistantname}: {Answer}")
                        SetAssistantStatus("Answering...")
                        TextToSpeech(Answer)
                        return True
                    except Exception as e:
                        print(f"Error in RealtimeSearchEngine: {e}")
                elif "exit" in queries:
                    QueryFinal = "Okay, Bye!"
                    Answer = ChatBot(QueryModifier(QueryFinal))
                    ShowTextToScreen(f"{Assistantname}: {Answer}")
                    SetAssistantStatus("Answering...")
                    TextToSpeech(Answer)
                    
                    # Clean up subprocesses before exit
                    for proc in subprocess_list:
                        try:
                            proc.terminate()
                        except:
                            pass
                    
                    os._exit(1)
                    
    except Exception as e:
        print(f"Error in MainExecution: {e}")
        import traceback
        traceback.print_exc()  # Print full traceback for debugging

# Thread for primary execution loop
def FirstThread():
    while True:
        try:
            CurrentStatus = GetMicrophoneStatus()
            print(f"Current Microphone Status: {CurrentStatus}")

            if CurrentStatus.lower() == "true":
                print("Executing MainExecution")
                MainExecution()
            elif CurrentStatus.lower() == "false":
                AIStatus = GetAssistantStatus()
                print(f"Current Assistant Status: {AIStatus}")

                if "Available..." in AIStatus:
                    sleep(0.1)
                else:
                    print("Setting Assistant Status to 'Available...'")
                    SetAssistantStatus("Available...")
            else:
                print("Unexpected Microphone Status value. Defaulting to 'False'.")
        except Exception as e:
            print(f"Error in FirstThread: {e}")
            import traceback
            traceback.print_exc()
            sleep(1)

# Thread for GUI execution
def SecondThread():
    try:
        GraphicalUserInterface()
    except Exception as e:
        print(f"Error in SecondThread: {e}")
        import traceback
        traceback.print_exc()

# Entry point
if __name__ == "__main__":
    print("Starting application...")  # Debug print
    InitialExecution()
   
    thread1 = threading.Thread(target=FirstThread, daemon=True)
    thread1.start()
    SecondThread()