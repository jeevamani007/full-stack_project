from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


class Automation:
    """
    Simple Selenium wrapper to scrape visible text from the TNPDS site.
    Optimized for use inside FastAPI routes (headless, auto-close, small wait).
    """

    def __init__(self):
        chrome_options = Options()
        # Run headless so no browser window pops up when called from the API/UI
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--disable-extensions")

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        # Small implicit wait so elements have time to load
        self.driver.implicitly_wait(5)

    def scrape_news(self) -> str:
        """
        Go to TNPDS, wait for the page body to load, and return joined paragraph text.
        """
        url = "https://www.tnpds.gov.in/"

        try:
            self.driver.get(url)

            # Wait until at least one <p> is present to avoid empty results
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "p"))
            )

            elements = self.driver.find_elements(By.TAG_NAME, "p")
            scraped_texts = [el.text.strip() for el in elements if el.text.strip()]

            if not scraped_texts:
                return "No text could be scraped from the page."

            # Limit to first N paragraphs so UI stays responsive
            max_paragraphs = 50
            full_text = "\n\n".join(scraped_texts[:max_paragraphs])
            return full_text

        except Exception as e:
            return f"Error while scraping: {e}"

        finally:
            # Always close the browser
            self.driver.quit()


def stream_news_sse():
    """
    Generator that yields Server-Sent Events (SSE) lines, one paragraph at a time.
    Used by FastAPI StreamingResponse to show streaming progress in the UI.
    """

    bot = Automation()
    url = "https://www.tnpds.gov.in/"

    try:
        bot.driver.get(url)

        WebDriverWait(bot.driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "p"))
        )

        elements = bot.driver.find_elements(By.TAG_NAME, "p")
        scraped_texts = [el.text.strip() for el in elements if el.text.strip()]

        if not scraped_texts:
            yield "data:No text could be scraped from the page.\n\n"
        else:
            max_paragraphs = 50
            for paragraph in scraped_texts[:max_paragraphs]:
                # Each SSE message must end with \n\n
                yield f"data:{paragraph}\n\n"

    except Exception as e:
        yield f"data:Error while scraping: {e}\n\n"

    finally:
        bot.driver.quit()
        # Let the client know we are done
        yield "data:[DONE]\n\n"


# Optional direct run for quick testing from terminal
if __name__ == "__main__":
    bot = Automation()
    result = bot.scrape_news()
    print("Scraped content:")
    print(result)
    print("\nScraping done!")