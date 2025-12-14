from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import time
import requests
import os

# Create folder to save images
os.makedirs("govt_scheme_images", exist_ok=True)

# Setup Chrome
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))

# Target website
url = "https://www.myscheme.gov.in/"  # Change to your actual govt URL
driver.get(url)
time.sleep(5)  # wait for page to load

# Example: find all scheme cards (modify based on site structure)
scheme_cards = driver.find_elements(By.CLASS_NAME, "scheme-card")

count = 1
for card in scheme_cards:
    # Get scheme name
    try:
        name = card.find_element(By.TAG_NAME, "h3").text
    except:
        name = "No Name"

    # Get image URL
    try:
        img_url = card.find_element(By.TAG_NAME, "img").get_attribute("src")
    except:
        img_url = None

    print(f"{count}. Scheme Name: {name}")

    # Download image
    if img_url:
        img_data = requests.get(img_url).content
        with open(f"govt_scheme_images/scheme_{count}.jpg", "wb") as f:
            f.write(img_data)
        print(f"   Image saved as scheme_{count}.jpg")

    print("-"*40)
    count += 1

driver.quit()
