import asyncio
from random import randint
from PIL import Image
import requests
from dotenv import load_dotenv
from time import sleep
import base64
import json
import os

# Load environment variables
load_dotenv()

# Get API key
hugging_face_api_key = os.getenv('HuggingFaceAPIKey')

if not hugging_face_api_key:
    print("Error: HuggingFaceAPIKey not found in .env file")
    print("Please make sure your .env file contains:")
    print("HuggingFaceAPIKey=your_actual_api_key_here")
    exit(1)

print("API key loaded successfully!")

# Set API URL and headers
API_URL = "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-xl-base-1.0"
headers = {"Authorization": f"Bearer {hugging_face_api_key}"}

# FIXED: Get the correct path relative to the script location
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)  # Go up one level from Backend to project root

print(f"Script directory: {script_dir}")
print(f"Project root: {project_root}")

# Ensure necessary folders exist
def ensure_directories():
    directories = [
        os.path.join(project_root, "Data"),
        os.path.join(project_root, "Frontend"),
        os.path.join(project_root, "Frontend", "Files")
    ]
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"Created directory: {directory}")

# Initialize directories
ensure_directories()

# FIXED: Use absolute path to the data file
data_file_path = os.path.join(project_root, "Frontend", "Files", "ImageGeneration.data")
print(f"Data file path: {data_file_path}")

if not os.path.exists(data_file_path):
    with open(data_file_path, "w") as f:
        f.write("test prompt, false")
    print(f"Created data file: {data_file_path}")
else:
    print(f"Data file already exists: {data_file_path}")

def open_images(prompt):
    folder_path = os.path.join(project_root, "Data")
    prompt = prompt.replace(" ", "_")
    files = [f"{prompt}{i}.jpg" for i in range(1, 5)]
    
    for jpg_file in files:
        image_path = os.path.join(folder_path, jpg_file)
        
        try:
            if os.path.exists(image_path):
                img = Image.open(image_path)
                print(f"Opening image: {image_path}")
                img.show()
                sleep(1)
            else:
                print(f"Image file not found: {image_path}")
        
        except IOError:
            print(f"Unable to open {image_path}. Ensure the image file exists and is valid.")

async def query(payload):
    try:
        print(f"Sending request to API...")
        response = await asyncio.to_thread(requests.post, API_URL, headers=headers, json=payload, timeout=60)
        print(f"API Response Status: {response.status_code}")
        
        if response.status_code == 503:
            print("Model is loading, please wait...")
            return None
        elif response.status_code == 401:
            print("Authentication failed. Check your API key.")
            return None
        elif response.status_code != 200:
            print(f"API Error: {response.status_code} - {response.text[:200]}")
            return None
            
        response.raise_for_status()
        return response.content
    except requests.exceptions.RequestException as e:
        print(f"Error querying API: {e}")
        return None

async def generate_images(prompt: str):
    print(f"Starting image generation for prompt: '{prompt}'")
    tasks = []
    for i in range(4):
        seed = randint(0, 1000000)
        payload = {
            "inputs": f"{prompt}, quality=4k, sharpness=maximum, Ultra High details, high resolution, seed={seed}"
        }
        task = asyncio.create_task(query(payload))
        tasks.append(task)
    
    responses = await asyncio.gather(*tasks)
    
    successful_saves = 0
    data_folder = os.path.join(project_root, "Data")
    
    for i, response_content in enumerate(responses):
        if response_content:
            try:
                # Check if response is actually image data
                if len(response_content) < 1000:  # Likely an error message
                    print(f"Response {i+1} seems to be an error: {response_content[:200]}")
                    continue
                    
                # Save the binary data directly as an image
                filename = os.path.join(data_folder, f"{prompt.replace(' ', '_')}{i + 1}.jpg")
                with open(filename, "wb") as f:
                    f.write(response_content)
                print(f"Image {i + 1} saved successfully as {filename}")
                successful_saves += 1
                
            except Exception as e:
                print(f"Error saving image {i + 1}: {e}")
        else:
            print(f"Failed to generate image {i + 1}")
    
    print(f"Successfully saved {successful_saves} out of 4 images")
    return successful_saves > 0

def GenerateImages(prompt: str):
    success = asyncio.run(generate_images(prompt))
    if success:
        open_images(prompt)
    else:
        print("No images were generated successfully")

# Test function to manually trigger image generation
def test_generation():
    test_prompt = "virat kohli cricket player"
    print(f"Testing image generation with prompt: '{test_prompt}'")
    GenerateImages(test_prompt)

# Main execution loop
print("Starting main loop...")
print(f"Monitoring file: {data_file_path}")

# Check what's currently in the file
try:
    with open(data_file_path, "r") as f:
        current_content = f.read().strip()
    print(f"Current file content: '{current_content}'")
except Exception as e:
    print(f"Error reading file: {e}")

# Add a counter to prevent infinite loops during debugging
loop_counter = 0
max_loops = 1000  # Prevent infinite loops during testing

while loop_counter < max_loops:
    try:
        loop_counter += 1
        
        # Check if file exists before trying to read it
        if not os.path.exists(data_file_path):
            print(f"Data file {data_file_path} not found. Creating it...")
            with open(data_file_path, "w") as f:
                f.write("test prompt, false")
            sleep(1)
            continue
        
        with open(data_file_path, "r") as f:
            data = str(f.read()).strip()
        
        if not data:
            print("Data file is empty, waiting...")
            sleep(1)
            continue
        
        print(f"Read from file: '{data}'")  # Debug output
        
        # Handle cases where there might not be a comma
        if "," in data:
            parts = data.split(",", 1)  # Split only on first comma
            if len(parts) == 2:
                prompt, status = parts
                prompt = prompt.strip()
                status = status.strip()
            else:
                print(f"Invalid data format in file: {data}")
                sleep(1)
                continue
        else:
            print(f"Invalid data format in file (no comma): {data}")
            sleep(1)
            continue
        
        print(f"Parsed - Prompt: '{prompt}', Status: '{status}'")  # Debug output
        
        if status.lower() == "true":
            print(f"Generating Images for prompt: '{prompt}'...")
            GenerateImages(prompt=prompt)
            
            # Reset the file
            with open(data_file_path, "w") as f:
                f.write("test prompt, false")
            print("Generation complete. File reset.")
            break
        else:
            if loop_counter % 10 == 0:  # Print status every 10 iterations
                print(f"Waiting for trigger... (loop {loop_counter})")
            sleep(1)
    
    except Exception as e:
        print(f"Error in main loop: {e}")
        sleep(1)
        continue

if loop_counter >= max_loops:
    print("Reached maximum loop iterations. Exiting.")
else:
    print("Script completed.")

# Uncomment the line below to test image generation manually
# test_generation()