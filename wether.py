"""
Tamil Nadu Rainfall Data Web Scraper
Scrapes rainfall data from TN Agrisnet website using Selenium
Optimized for FastAPI integration with automatic daily scraping
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import pandas as pd
import time
import json
from datetime import datetime, date
from typing import List, Dict, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RainfallDataScraper:
    """
    A class to scrape rainfall data from Tamil Nadu Agrisnet website
    """
    
    def __init__(self, url, headless=False):
        """
        Initialize the scraper with URL and browser settings
        
        Args:
            url (str): Target URL to scrape
            headless (bool): Run browser in headless mode
        """
        self.url = url
        self.driver = None
        self.headless = headless
        self.data = []
        
    def setup_driver(self):
        """
        Setup Chrome WebDriver with optimized options for production
        """
        try:
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument('--headless')
            
            # Production-ready options
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Try to initialize driver
            try:
                self.driver = webdriver.Chrome(options=chrome_options)
            except Exception as e:
                logger.warning(f"Chrome driver initialization failed: {e}, trying without service")
                self.driver = webdriver.Chrome(options=chrome_options)
            
            self.driver.maximize_window()
            logger.info("✓ WebDriver initialized successfully")
            
        except Exception as e:
            logger.error(f"✗ Failed to initialize WebDriver: {e}")
            raise
        
    def load_page(self, wait_time=10):
        """
        Load the target webpage
        
        Args:
            wait_time (int): Maximum time to wait for page load
        """
        try:
            print(f"Loading page: {self.url}")
            self.driver.get(self.url)
            
            # Wait for table to load
            WebDriverWait(self.driver, wait_time).until(
                EC.presence_of_element_located((By.TAG_NAME, "table"))
            )
            
            time.sleep(3)  # Additional wait for dynamic content
            logger.info("✓ Page loaded successfully")
            
        except TimeoutException as e:
            logger.error(f"✗ Page load timeout: {e}")
            raise
        except Exception as e:
            logger.error(f"✗ Error loading page: {e}")
            raise
            
    def extract_table_data(self):
        """
        Extract rainfall data from the table
        
        Returns:
            list: List of dictionaries containing rainfall data
        """
        try:
            # Find the rainfall table
            table = self.driver.find_element(By.TAG_NAME, "table")
            
            # Extract headers
            headers = []
            header_row = table.find_element(By.TAG_NAME, "thead").find_element(By.TAG_NAME, "tr")
            header_cells = header_row.find_elements(By.TAG_NAME, "th")
            
            for cell in header_cells:
                headers.append(cell.text.strip())
            
            logger.info(f"✓ Headers extracted: {headers}")
            
            # Extract data rows
            tbody = table.find_element(By.TAG_NAME, "tbody")
            rows = tbody.find_elements(By.TAG_NAME, "tr")
            
            self.data = []
            
            for row_idx, row in enumerate(rows):
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    
                    if len(cells) > 0:
                        row_data = {}
                        
                        for i, cell in enumerate(cells):
                            if i < len(headers):
                                header_key = headers[i]
                                cell_value = cell.text.strip()
                                row_data[header_key] = cell_value
                        
                        # Only add non-empty rows
                        if row_data:
                            self.data.append(row_data)
                            
                except Exception as e:
                    logger.warning(f"⚠ Error extracting row {row_idx}: {e}")
                    continue
            
            logger.info(f"✓ Extracted {len(self.data)} rows of data")
            return self.data
            
        except NoSuchElementException as e:
            print(f"✗ Error finding table elements: {e}")
            raise
            
    def get_location_data(self, location_name):
        """
        Get rainfall data for a specific location
        
        Args:
            location_name (str): Name of the location
            
        Returns:
            dict: Rainfall data for the location or None if not found
        """
        for row in self.data:
            if row.get('Location', '').upper() == location_name.upper():
                return row
        return None
    
    def filter_by_pdn(self, min_pdn=None, max_pdn=None):
        """
        Filter data by PDN (Percentage Departure from Normal) range
        
        Args:
            min_pdn (float): Minimum PDN value
            max_pdn (float): Maximum PDN value
            
        Returns:
            list: Filtered data
        """
        filtered = []
        
        for row in self.data:
            try:
                # Try to extract current monsoon PDN
                pdn_key = [k for k in row.keys() if 'PDN' in k]
                if pdn_key:
                    pdn_value = float(row[pdn_key[-1]])
                    
                    if min_pdn is not None and pdn_value < min_pdn:
                        continue
                    if max_pdn is not None and pdn_value > max_pdn:
                        continue
                    
                    filtered.append(row)
            except (ValueError, KeyError):
                continue
                
        return filtered
    
    def save_to_csv(self, filename=None):
        """
        Save scraped data to CSV file
        
        Args:
            filename (str): Output filename (optional)
        """
        if not self.data:
            print("✗ No data to save")
            return
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"rainfall_data_{timestamp}.csv"
        
        df = pd.DataFrame(self.data)
        df.to_csv(filename, index=False)
        print(f"✓ Data saved to {filename}")
        
    def save_to_excel(self, filename=None):
        """
        Save scraped data to Excel file
        
        Args:
            filename (str): Output filename (optional)
        """
        if not self.data:
            logger.warning("✗ No data to save")
            return None
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d")
            filename = f"tamil_nadu_rainfall.xlsx"
        
        try:
            df = pd.DataFrame(self.data)
            df.to_excel(filename, index=False, engine='openpyxl')
            logger.info(f"✓ Data saved to {filename}")
            return filename
        except Exception as e:
            logger.error(f"✗ Error saving to Excel: {e}")
            raise
    
    def get_data_as_json(self) -> str:
        """
        Get scraped data as JSON string
        
        Returns:
            str: JSON string representation of data
        """
        if not self.data:
            return "[]"
        return json.dumps(self.data, ensure_ascii=False, indent=2)
    
    def get_data_for_database(self, scrape_date: date) -> List[Dict]:
        """
        Format data for database insertion
        
        Args:
            scrape_date: Date when data was scraped
            
        Returns:
            List[Dict]: Formatted data ready for database insertion
        """
        formatted_data = []
        
        for row in self.data:
            # Extract location (first column usually)
            location = None
            for key in ['Location', 'location', 'District', 'district', 'Station', 'station']:
                if key in row:
                    location = row[key]
                    break
            
            if not location:
                # Use first non-empty value as location
                location = next(iter(row.values())) if row else "Unknown"
            
            # Store raw data as JSON
            raw_data_json = json.dumps(row, ensure_ascii=False)
            
            # Extract common fields
            db_row = {
                'scrape_date': scrape_date,
                'location': location,
                'raw_data': raw_data_json,
            }
            
            # Map common rainfall fields
            field_mapping = {
                'Current Monsoon': 'current_monsoon_rainfall',
                'Normal': 'normal_rainfall',
                'PDN': 'pdn',
                'Percentage Departure from Normal': 'pdn',
            }
            
            for source_key, target_key in field_mapping.items():
                for row_key in row.keys():
                    if source_key.lower() in row_key.lower():
                        db_row[target_key] = row[row_key]
                        break
            
            # Extract monthly data if present
            months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
            for month in months:
                for row_key in row.keys():
                    if month.lower() in row_key.lower():
                        db_row[f'{month.lower()}_rainfall'] = row[row_key]
                        break
            
            formatted_data.append(db_row)
        
        return formatted_data
        
    def print_summary(self):
        """
        Print summary statistics of the scraped data
        """
        if not self.data:
            print("✗ No data available")
            return
        
        print("\n" + "="*60)
        print("RAINFALL DATA SUMMARY")
        print("="*60)
        print(f"Total locations: {len(self.data)}")
        
        # Print first few rows
        print("\nSample Data (First 5 locations):")
        print("-"*60)
        
        for i, row in enumerate(self.data[:5]):
            print(f"\n{i+1}. {row.get('Location', 'N/A')}")
            for key, value in row.items():
                if key != 'Location':
                    print(f"   {key}: {value}")
        
        print("\n" + "="*60)
        
    def close(self):
        """
        Close the WebDriver
        """
        if self.driver:
            self.driver.quit()
            print("✓ WebDriver closed")


def main():
    """
    Main function to demonstrate the scraper usage
    """
    # Target URL
    url = "https://www.tnagrisnet.tn.gov.in/ARS/home/rainfall"
    
    # Create scraper instance
    scraper = RainfallDataScraper(url, headless=False)
    
    try:
        # Setup driver and load page
        scraper.setup_driver()
        scraper.load_page()
        
        # Extract data
        data = scraper.extract_table_data()
        
        # Print summary
        scraper.print_summary()
        
        # Save data
        scraper.save_to_csv("tamil_nadu_rainfall.csv")
        scraper.save_to_excel("tamil_nadu_rainfall.xlsx")
        
        # Example: Get specific location data
        print("\n" + "="*60)
        print("SPECIFIC LOCATION QUERY")
        print("="*60)
        chennai_data = scraper.get_location_data("CHENNAI")
        if chennai_data:
            print("\nChennai Rainfall Data:")
            for key, value in chennai_data.items():
                print(f"  {key}: {value}")
        
        # Example: Filter by PDN
        print("\n" + "="*60)
        print("FILTERED DATA (PDN > 0)")
        print("="*60)
        positive_pdn = scraper.filter_by_pdn(min_pdn=0)
        print(f"\nLocations with positive PDN: {len(positive_pdn)}")
        for loc in positive_pdn:
            print(f"  - {loc.get('Location', 'N/A')}")
        
    except Exception as e:
        print(f"\n✗ Error occurred: {e}")
        
    finally:
        # Close driver
        scraper.close()


if __name__ == "__main__":
    main()