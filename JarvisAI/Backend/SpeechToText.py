from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from dotenv import dotenv_values
import os
import mtranslate as mt

# Load environment variables
env_vars = dotenv_values(".env")
InputLanguage = env_vars.get("InputLanguage", "en-US")  # Default to en-US if not set

# HTML content with speech recognition
HtmlCode = '''<!DOCTYPE html>
<html lang="en">
<head>
    <title>Speech Recognition</title>
</head>
<body>
    <button id="start" onclick="startRecognition()">Start Recognition</button>
    <button id="end" onclick="stopRecognition()">Stop Recognition</button>
    <p id="output"></p>
    <script>
        const output = document.getElementById('output');
        let recognition;

        function startRecognition() {
            recognition = new webkitSpeechRecognition() || new SpeechRecognition();
            recognition.lang = '';
            recognition.continuous = true;

            recognition.onresult = function(event) {
                const transcript = event.results[event.results.length - 1][0].transcript;
                output.textContent += transcript;
            };

            recognition.onend = function() {
                recognition.start();
            };
            recognition.start();
        }

        function stopRecognition() {
            recognition.stop();
            output.innerHTML = "";
        }
    </script>
</body>
</html>'''

# Inject Input Language
HtmlCode = HtmlCode.replace("recognition.lang = '';", f"recognition.lang = '{InputLanguage}';")

# Save HTML to file
os.makedirs("Data", exist_ok=True)
with open("Data/Voice.html", "w", encoding="utf-8") as f:
    f.write(HtmlCode)

# Construct local file URL
current_dir = os.getcwd()
Link = f"file:///{current_dir}/Data/Voice.html".replace("\\", "/")

# Setup Chrome options
chrome_options = Options()

# Try to find Chrome installation (check multiple possible locations)
chrome_paths = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Google\Chrome Beta\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome Beta\Application\chrome.exe",
    r"C:\Users\{}\AppData\Local\Google\Chrome\Application\chrome.exe".format(os.getenv('USERNAME')),
    r"C:\Users\{}\AppData\Local\Google\Chrome Beta\Application\chrome.exe".format(os.getenv('USERNAME'))
]

chrome_found = False
for path in chrome_paths:
    if os.path.exists(path):
        chrome_options.binary_location = path
        chrome_found = True
        print(f"✅ Found Chrome at: {path}")
        break

if not chrome_found:
    print("⚠️ Using default Chrome installation (no custom path set)")

# Add Chrome options for speech recognition
chrome_options.add_argument("--use-fake-ui-for-media-stream")
chrome_options.add_argument("--use-fake-device-for-media-stream")
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_argument("--start-maximized")
chrome_options.add_argument("--disable-web-security")
chrome_options.add_argument("--allow-running-insecure-content")
chrome_options.add_argument("--disable-features=VizDisplayCompositor")
chrome_options.add_argument("--autoplay-policy=no-user-gesture-required")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--remote-debugging-port=9222")
chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# Add experimental options for media access
chrome_options.add_experimental_option("useAutomationExtension", False)
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('prefs', {
    'profile.default_content_setting_values.media_stream_mic': 1,
    'profile.default_content_setting_values.media_stream_camera': 1,
    'profile.default_content_setting_values.geolocation': 1,
    'profile.default_content_setting_values.notifications': 1
})

# Use ChromeDriverManager to automatically handle driver installation
try:
    print("🔄 Setting up ChromeDriver...")
    # This will automatically download and manage the correct ChromeDriver version
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    print("✅ ChromeDriver initialized successfully using ChromeDriverManager")
    print("✅ Browser opened successfully")
except Exception as e:
    print(f"❌ Error initializing ChromeDriver: {str(e)}")
    print("\n🔧 Troubleshooting suggestions:")
    print("1. Make sure Google Chrome is installed")
    print("2. Update Chrome to the latest version")
    print("3. Try running: pip install --upgrade webdriver-manager")
    print("4. Check if any antivirus is blocking the driver")
    exit(1)

# Setup temp status path
TempDirPath = os.path.join(current_dir, "Frontend", "Files")
os.makedirs(TempDirPath, exist_ok=True)

def SetAssistantStatus(Status):
    try:
        with open(os.path.join(TempDirPath, "Status.data"), "w", encoding='utf-8') as file:
            file.write(Status)
    except Exception as e:
        print(f"Error setting status: {e}")

def QueryModifier(Query):
    new_query = Query.lower().strip()
    query_words = new_query.split()
    question_words = ["how", "what", "who", "where", "when", "why", "which", "whose", "whom", "can you"]

    if any(word + " " in new_query for word in question_words):
        if query_words[-1][-1] in ['.', '?', '!']:
            new_query = new_query[:-1] + "?"
        else:
            new_query += "?"
    else:
        if query_words[-1][-1] in ['.', '?', '!']:
            new_query = new_query[:-1] + "."
        else:
            new_query += "."

    return new_query.capitalize()

def UniversalTranslator(Text):
    try:
        english_translation = mt.translate(Text, "en", "auto")
        return english_translation
    except Exception as e:
        print(f"Translation error: {e}")
        return Text  # Return original text if translation fails

def SpeechRecognition():
    try:
        print(f"Opening URL: {Link}")
        driver.get(Link)
        
        # Wait a moment for page to load
        import time
        time.sleep(2)
        
        # Start recognition
        start_button = driver.find_element(By.ID, "start")
        start_button.click()
        print("🎤 Speech recognition started...")

        while True:
            try:
                Text = driver.find_element(By.ID, "output").text
                if Text.strip():  # Check if there's actual text content
                    print(f"📝 Captured text: {Text}")
                    driver.find_element(By.ID, "end").click()
                    
                    if InputLanguage.lower().startswith("en"):
                        return QueryModifier(Text)
                    else:
                        SetAssistantStatus("Translating...")
                        translated = UniversalTranslator(Text)
                        print(f"🌐 Translated: {translated}")
                        return QueryModifier(translated)
                        
                # Small delay to prevent excessive CPU usage
                time.sleep(0.5)
                
            except Exception as inner_e:
                print(f"Inner loop error: {inner_e}")
                time.sleep(1)
                continue
                
    except Exception as e:
        print(f"❌ Speech recognition error: {e}")
        return None

# Cleanup function
def cleanup():
    try:
        driver.quit()
        print("🧹 Browser closed successfully")
    except:
        pass

# Run the assistant
if __name__ == "__main__":
    try:
        print("🚀 Starting speech recognition assistant...")
        print(f"🗣️ Input language: {InputLanguage}")
        
        while True:
            Text = SpeechRecognition()
            if Text:
                print(f"✅ Final output: {Text}")
            else:
                print("❌ No text captured, retrying...")
                
    except KeyboardInterrupt:
        print("\n⏹️ Stopping assistant...")
    except Exception as e:
        print(f"❌ Main loop error: {e}")
    finally:
        cleanup()