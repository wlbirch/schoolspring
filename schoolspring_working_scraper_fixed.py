# schoolspring_working_scraper_fixed.py
# SchoolSpring scraper with correct selectors

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
import pandas as pd
from datetime import datetime
import time
import re
import os

class SchoolSpringWorkingScraper:
    def __init__(self):
        """Initialize the scraper"""
        
        # Chrome options
        self.chrome_options = Options()
        self.chrome_options.add_argument("--no-sandbox")
        self.chrome_options.add_argument("--disable-dev-shm-usage")
        self.chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        self.chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.chrome_options.add_experimental_option('useAutomationExtension', False)
        self.chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36')
        
        self.driver = None
        self.jobs_url = "https://www.schoolspring.com/jobs"
        
        # Job titles to search
        self.job_titles = [
            "Specialist",
            "Analyst",
            "Director",
            "Technician",
            "Manager",
            "Coordinator"
        ]
        
        self.all_jobs = []
        
        # Create screenshots directory if it doesn't exist
        self.screenshot_dir = "screenshots"
        if not os.path.exists(self.screenshot_dir):
            try:
                os.makedirs(self.screenshot_dir)
                print(f"Created directory: {self.screenshot_dir}")
            except Exception as e:
                print(f"Could not create screenshots directory: {e}")
                self.screenshot_dir = ""
    
    def start_driver(self):
        """Start Chrome driver"""
        if not self.driver:
            try:
                from chromedriver_py import binary_path
                service = Service(executable_path=binary_path)
                self.driver = webdriver.Chrome(service=service, options=self.chrome_options)
            except:
                self.driver = webdriver.Chrome(options=self.chrome_options)
            
            self.driver.set_page_load_timeout(30)
            self.driver.implicitly_wait(10)
            print("✓ Chrome driver started")
    
    def take_screenshot(self, name):
        """Take a screenshot for debugging"""
        if not self.screenshot_dir:
            return
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            filename = f"{self.screenshot_dir}/{name}_{timestamp}.png"
            self.driver.save_screenshot(filename)
            print(f"   📸 Screenshot saved: {filename}")
        except Exception as e:
            print(f"   ⚠️ Screenshot error: {e}")
    
    def go_to_jobs_page(self):
        """Go to jobs page"""
        
        print("\n" + "="*60)
        print("NAVIGATING TO JOBS PAGE")
        print("="*60)
        
        print(f"\n1. Going to: {self.jobs_url}")
        self.driver.get(self.jobs_url)
        time.sleep(3)
        
        current_url = self.driver.current_url
        print(f"   Current URL: {current_url}")
        
        # Check if we need to handle popup or login
        page_source = self.driver.page_source.lower()
        
        if "welcome to the new schoolspring" in page_source or 'login' in current_url:
            print("\n⚠️  Login or popup detected")
            print("Please:")
            print("1. Handle any popups")
            print("2. Login if needed")
            print("3. Make sure you're on the job search page")
            
            self.take_screenshot("login_required")
            input("\n>>> Press ENTER when ready to search <<<\n")
        else:
            print("\n✓ Ready to search")
    
    def find_search_box(self):
        """Find the search box"""
        
        search_selectors = [
            "input[type='search']",
            "input[placeholder*='search' i]",
            "input[placeholder*='keyword' i]",
            "input[placeholder*='job' i]",
            "input[name='q']",
            "input[name='keywords']",
            "#search",
            "input.form-control",  # Added more specific selector
            ".search-input",       # Added class-based selector
            "input[type='text']"
        ]
        
        for selector in search_selectors:
            try:
                search_box = self.driver.find_element(By.CSS_SELECTOR, selector)
                if search_box.is_displayed() and search_box.is_enabled():
                    print(f"   ✓ Found search box with selector: {selector}")
                    return search_box
            except:
                continue
        
        # If we couldn't find the search box with CSS selectors, try XPath
        try:
            xpath_options = [
                "//input[@placeholder='Search Jobs']",
                "//input[contains(@placeholder, 'search')]",
                "//input[contains(@placeholder, 'job')]",
                "//div[contains(@class, 'search')]//input",
                "//form//input[@type='text']"
            ]
            
            for xpath in xpath_options:
                try:
                    search_box = self.driver.find_element(By.XPATH, xpath)
                    if search_box.is_displayed() and search_box.is_enabled():
                        print(f"   ✓ Found search box with XPath: {xpath}")
                        return search_box
                except:
                    continue
        except:
            pass
        
        print("   ⚠️ Could not find search box with any selector")
        self.take_screenshot("search_box_missing")
        return None
    
    def search_jobs(self, keyword):
        """Search for jobs with specific keyword"""
        
        print(f"\n🔍 Searching for: {keyword}")
        
        jobs_found = []
        
        try:
            # Find search box
            search_box = self.find_search_box()
            
            if not search_box:
                print("   ✗ Could not find search box")
                return jobs_found
            
            # Clear and enter search term
            self.driver.execute_script("arguments[0].value = '';", search_box)
            time.sleep(0.5)
            search_box.clear()
            time.sleep(0.5)
            search_box.send_keys(keyword)
            time.sleep(0.5)
            
            # Submit search
            search_box.send_keys(Keys.RETURN)
            print("   ✓ Search submitted")
            
            # Wait for results to load
            print("   Waiting for results...")
            time.sleep(5)
            
            # Take screenshot of search results
            self.take_screenshot(f"search_results_{keyword}")
            
            # Extract job listings
            jobs_found = self.extract_job_listings(keyword)
            
            if jobs_found:
                print(f"   ✓ Found {len(jobs_found)} jobs")
                
                # Show sample
                print("   Sample jobs:")
                for job in jobs_found[:3]:
                    print(f"     - {job['title']}")
                    if job['company']:
                        print(f"       at {job['company']}")
            else:
                print("   ✗ No jobs found")
                self.take_screenshot(f"no_jobs_found_{keyword}")
            
            # Navigate back to jobs page for next search
            self.driver.get(self.jobs_url)
            time.sleep(2)
            
        except Exception as e:
            print(f"   ✗ Search error: {e}")
            self.take_screenshot(f"search_error_{keyword}")
            
            # Try to recover
            try:
                self.driver.get(self.jobs_url)
                time.sleep(2)
            except:
                pass
        
        return jobs_found
    
    def extract_job_listings(self, keyword):
        """Extract job listings from search results"""
        
        jobs = []
        
        print("   Extracting job listings...")
        
        # Updated selectors - start with the most specific and move to more general
        job_selectors = [
            "div.card-div",  # This seemed to work in the error logs
            "div.job-card",
            ".job-listing",
            ".card",
            "div.joblist-div",
            "div[data-job-id]",
            "div.job"
        ]
        
        # Track which selector worked
        successful_selector = None
        job_elements = []
        
        for selector in job_selectors:
            try:
                # Wait for job listings to be present with a shorter timeout
                wait = WebDriverWait(self.driver, 5)
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                
                # Find all job listings
                job_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                
                if job_elements and len(job_elements) > 0:
                    successful_selector = selector
                    print(f"   Found {len(job_elements)} elements with selector: {selector}")
                    break
            except Exception as e:
                continue
        
        # If no selectors worked, try an XPath approach
        if not job_elements:
            try:
                # Look for job cards using XPath
                job_elements = self.driver.find_elements(
                    By.XPATH, 
                    "//div[contains(@class, 'card') or contains(@class, 'job')]"
                )
                if job_elements:
                    print(f"   Found {len(job_elements)} elements with XPath")
                    successful_selector = "XPath: //div[contains(@class, 'card') or contains(@class, 'job')]"
            except Exception as e:
                print(f"   XPath search failed: {e}")
        
        # If we found job elements, process them
        if job_elements:
            # Take a screenshot with the job elements
            self.take_screenshot(f"job_elements_found_{keyword}")
            
            # Log HTML of the first element for debugging
            if len(job_elements) > 0:
                try:
                    html = job_elements[0].get_attribute('outerHTML')
                    print(f"   First element HTML structure (truncated):")
                    print(f"   {html[:150]}...")
                except:
                    pass
            
            # Process each job element with improved error handling
            for idx, element in enumerate(job_elements):
                try:
                    job = self.parse_job_element(element, keyword, idx)
                    if job and job['title']:
                        print(f"   ✓ Successfully parsed job {idx+1}: {job['title'][:30]}...")
                        jobs.append(job)
                    else:
                        print(f"   ⚠️ Job {idx+1} had no title - skipping")
                except Exception as e:
                    print(f"   ⚠️ Error parsing job {idx+1}: {e}")
                    continue
        else:
            print("   ✗ No job elements found with any selector")
            self.take_screenshot(f"no_job_elements_{keyword}")
            
            # Check if we have "No results found" message
            try:
                no_results = self.driver.find_element(
                    By.XPATH, 
                    "//*[contains(text(), 'No results') or contains(text(), 'no matches') or contains(text(), 'No jobs found')]"
                )
                if no_results:
                    print(f"   💬 Website message: \"{no_results.text}\"")
            except:
                pass
                
        return jobs
    
    def parse_job_element(self, element, keyword, idx):
        """Parse individual job element"""
        
        job = {
            'id': f"{keyword}_{idx}_{datetime.now().strftime('%Y%m%d%H%M')}",
            'site': 'schoolspring',
            'job_url': '',
            'job_url_direct': '',
            'title': '',
            'company': '',
            'location': '',
            'date_posted': datetime.now().strftime('%Y-%m-%d'),
            'job_type': '',
            'salary_source': '',
            'interval': '',
            'min_amount': None,
            'max_amount': None,
            'currency': 'USD',
            'is_remote': False,
            'job_level': '',
            'job_function': 'Education',
            'listing_type': None,
            'emails': '',
            'description': '',
            'company_industry': 'Education',
            'company_url': '',
            'company_logo': '',
            'company_url_direct': '',
            'company_addresses': '',
            'company_num_employees': '',
            'company_revenue': '',
            'company_description': '',
            'skills': None,
            'experience_range': None,
            'company_rating': None,
            'company_reviews_count': None,
            'vacancy_count': None,
            'work_from_home_type': None,
            'summary': '',
            'essential_functions': '',
            'education': '',
            'experience': ''
        }
        
        try:
            # Use JavaScript to get full text content
            full_text = self.driver.execute_script(
                "return arguments[0].textContent || arguments[0].innerText", 
                element
            ).strip()
            
            # Find the job title using multiple approaches
            # 1. Look for h tags
            for h_tag in ['h2', 'h3', 'h4', 'h1']:
                try:
                    title_element = element.find_element(By.TAG_NAME, h_tag)
                    if title_element and title_element.text.strip():
                        job['title'] = title_element.text.strip()
                        break
                except:
                    continue
            
            # 2. Look for links (a tags) that might contain the job title
            if not job['title']:
                links = element.find_elements(By.TAG_NAME, "a")
                for link in links:
                    try:
                        href = link.get_attribute('href') or ""
                        text = link.text.strip()
                        
                        # If the link goes to a job page and has text, it's likely the job title
                        if text and len(text) > 5 and ('job' in href or 'position' in href or 'vacancy' in href):
                            job['title'] = text
                            job['job_url'] = href
                            job['job_url_direct'] = href
                            break
                            
                        # Even if we're not sure it's a job link, take the longest text
                        if text and len(text) > len(job['title']):
                            job['title'] = text
                            # Only set the URL if we haven't found one yet
                            if not job['job_url'] and href:
                                job['job_url'] = href
                                job['job_url_direct'] = href
                    except:
                        continue
            
            # 3. If we still don't have a job URL, look for any link in the element
            if job['title'] and not job['job_url']:
                links = element.find_elements(By.TAG_NAME, "a")
                for link in links:
                    try:
                        href = link.get_attribute('href')
                        if href:
                            job['job_url'] = href
                            job['job_url_direct'] = href
                            break
                    except:
                        continue
            
            # Parse the text content
            lines = [line.strip() for line in full_text.split('\n') if line.strip()]
            
            # Extract company name, location, etc.
            for i, line in enumerate(lines):
                # Skip if this line is the title
                if line == job['title']:
                    continue
                
                # Company/School - usually after the title
                if not job['company'] and i < len(lines)-1 and any(word in line.lower() for word in 
                    ['school', 'district', 'academy', 'college', 'university', 'education', 'isd', 'usd']):
                    job['company'] = line
                
                # Location - look for city, state pattern
                if not job['location'] and (',' in line or any(state in line for state in 
                    [' AL', ' AK', ' AZ', ' AR', ' CA', ' CO', ' CT', ' DE', ' FL', ' GA', 
                     ' HI', ' ID', ' IL', ' IN', ' IA', ' KS', ' KY', ' LA', ' ME', ' MD', 
                     ' MA', ' MI', ' MN', ' MS', ' MO', ' MT', ' NE', ' NV', ' NH', ' NJ', 
                     ' NM', ' NY', ' NC', ' ND', ' OH', ' OK', ' OR', ' PA', ' RI', ' SC', 
                     ' SD', ' TN', ' TX', ' UT', ' VT', ' VA', ' WA', ' WV', ' WI', ' WY'])):
                    job['location'] = line
                
                # Date posted - look for date patterns
                if 'posted' in line.lower() or any(word in line.lower() for word in 
                    ['today', 'yesterday', 'days ago', 'week', 'month']):
                    job['date_posted'] = self.parse_date(line)
                
                # Job type
                if any(word in line.lower() for word in 
                    ['full-time', 'part-time', 'contract', 'temporary', 'permanent']):
                    job['job_type'] = self.normalize_job_type(line)
            
            # If we still don't have company and location, try different approaches
            if not job['company']:
                # Check for elements with specific classes
                try:
                    company_elem = element.find_element(By.CSS_SELECTOR, ".company, .organization, .school")
                    if company_elem:
                        job['company'] = company_elem.text.strip()
                except:
                    # If we have multiple lines, second line is often the company
                    if len(lines) > 1 and job['title'] != lines[1]:
                        job['company'] = lines[1]
            
            if not job['location']:
                try:
                    location_elem = element.find_element(By.CSS_SELECTOR, ".location")
                    if location_elem:
                        job['location'] = location_elem.text.strip()
                except:
                    # If third line exists and isn't the title or company, it might be location
                    if len(lines) > 2 and job['title'] != lines[2] and job['company'] != lines[2]:
                        job['location'] = lines[2]
            
            # Extract salary if available
            salary_pattern = re.search(r'\$(\d+[,\d]*)(?:\s*-\s*\$?(\d+[,\d]*))?', full_text)
            if salary_pattern:
                job['min_amount'] = float(salary_pattern.group(1).replace(',', ''))
                if salary_pattern.group(2):
                    job['max_amount'] = float(salary_pattern.group(2).replace(',', ''))
                job['salary_source'] = 'posting'
                
                # Try to determine interval
                if 'per hour' in full_text.lower() or '/hr' in full_text.lower():
                    job['interval'] = 'hourly'
                elif 'per year' in full_text.lower() or '/year' in full_text.lower() or 'annual' in full_text.lower():
                    job['interval'] = 'yearly'
                elif 'per month' in full_text.lower() or '/month' in full_text.lower():
                    job['interval'] = 'monthly'
            
            # Create summary from full text
            job['summary'] = full_text[:500] + '...' if len(full_text) > 500 else full_text
            
            # Extract job ID from URL if available
            if job['job_url']:
                id_match = re.search(r'/job/(\d+)', job['job_url'])
                if id_match:
                    job['id'] = id_match.group(1)
                    
            # Check for remote jobs
            if any(word in full_text.lower() for word in ['remote', 'work from home', 'telecommute', 'virtual']):
                job['is_remote'] = True
                
                # Determine work from home type
                if 'hybrid' in full_text.lower():
                    job['work_from_home_type'] = 'hybrid'
                elif 'full' in full_text.lower() and 'remote' in full_text.lower():
                    job['work_from_home_type'] = 'fully_remote'
            
        except Exception as e:
            print(f"     ⚠️ Parse error: {e}")
        
        return job
    
    def normalize_job_type(self, text):
        """Normalize job type"""
        text_lower = text.lower()
        if 'full' in text_lower and 'time' in text_lower:
            return 'fulltime'
        elif 'part' in text_lower and 'time' in text_lower:
            return 'parttime'
        elif 'contract' in text_lower:
            return 'contract'
        elif 'temporary' in text_lower or 'temp' in text_lower:
            return 'temporary'
        elif 'permanent' in text_lower:
            return 'permanent'
        return ''
    
    def parse_date(self, date_str):
        """Parse date string"""
        date_lower = date_str.lower()
        today = datetime.now()
        
        if 'today' in date_lower:
            return today.strftime('%Y-%m-%d')
        elif 'yesterday' in date_lower:
            return (today - pd.Timedelta(days=1)).strftime('%Y-%m-%d')
        elif 'days ago' in date_lower:
            match = re.search(r'(\d+)\s*days?\s*ago', date_lower)
            if match:
                days = int(match.group(1))
                return (today - pd.Timedelta(days=days)).strftime('%Y-%m-%d')
        elif 'week' in date_lower:
            match = re.search(r'(\d+)\s*weeks?\s*ago', date_lower)
            if match:
                weeks = int(match.group(1))
                return (today - pd.Timedelta(weeks=weeks)).strftime('%Y-%m-%d')
        elif 'month' in date_lower:
            match = re.search(r'(\d+)\s*months?\s*ago', date_lower)
            if match:
                months = int(match.group(1))
                # Approximate - months vary in length
                return (today - pd.Timedelta(days=months*30)).strftime('%Y-%m-%d')
        
        # Try to extract a date directly
        date_match = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', date_str)
        if date_match:
            month, day, year = map(int, date_match.groups())
            if year < 100:
                year += 2000  # Assume 2-digit year is in the 2000s
            try:
                return datetime(year, month, day).strftime('%Y-%m-%d')
            except:
                pass
                
        return today.strftime('%Y-%m-%d')
    
    def get_job_details(self, job_url):
        """Get detailed job information from job detail page"""
        
        try:
            self.driver.get(job_url)
            time.sleep(2)
            
            details = {}
            
            # Take screenshot of job details page
            self.take_screenshot(f"job_details_page")
            
            # Get job description using multiple selectors
            description_selectors = [
                ".jobDescription-value",
                ".job-description",
                "#job-description",
                ".description",
                "[data-test='job-description']",
                "div.description",
                ".jobDetailDescription"
            ]
            
            for selector in description_selectors:
                try:
                    desc_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if desc_elem:
                        full_description = desc_elem.text
                        details['description'] = full_description
                        
                        # Parse sections from description
                        # Look for Summary section
                        if 'Summary' in full_description:
                            summary_match = re.search(r'Summary[:\s]+(.+?)(?=Essential Functions|Education|Experience|$)', 
                                                    full_description, re.IGNORECASE | re.DOTALL)
                            if summary_match:
                                details['summary'] = summary_match.group(1).strip()
                        
                        # Look for Essential Functions
                        if 'Essential Functions' in full_description:
                            functions_match = re.search(r'Essential Functions[:\s]+(.+?)(?=Education|Experience|$)', 
                                                      full_description, re.IGNORECASE | re.DOTALL)
                            if functions_match:
                                details['essential_functions'] = functions_match.group(1).strip()
                        
                        # Look for Education requirements
                        if 'Education' in full_description:
                            education_match = re.search(r'Education[:\s]+(.+?)(?=Experience|$)', 
                                                      full_description, re.IGNORECASE | re.DOTALL)
                            if education_match:
                                details['education'] = education_match.group(1).strip()
                        
                        # Look for Experience requirements
                        if 'Experience' in full_description:
                            experience_match = re.search(r'Experience[:\s]+(.+?)$', 
                                                       full_description, re.IGNORECASE | re.DOTALL)
                            if experience_match:
                                details['experience'] = experience_match.group(1).strip()
                                
                        break  # We found and processed the description, no need to try other selectors
                except:
                    continue
            
            return details
            
        except Exception as e:
            print(f"   ⚠️ Error getting job details: {e}")
            return {}
    
    def run_scraping(self, get_full_details=False):
        """Run the complete scraping process"""
        
        print("\n" + "="*60)
        print("STARTING JOB SCRAPING")
        print("="*60)
        
        all_jobs = []
        
        # Go to jobs page
        self.go_to_jobs_page()
        
        # Search for each job title
        for i, title in enumerate(self.job_titles):
            print(f"\n[{i+1}/{len(self.job_titles)}] {title}")
            
            jobs = self.search_jobs(title)
            
            # Optionally get full details for each job
            if get_full_details and jobs:
                print(f"\n   Getting full details for {len(jobs)} jobs...")
                for j, job in enumerate(jobs):
                    if job['job_url']:
                        print(f"   [{j+1}/{len(jobs)}] Getting details for: {job['title'][:50]}...")
                        details = self.get_job_details(job['job_url'])
                        job.update(details)
                        time.sleep(1)  # Be polite
            
            all_jobs.extend(jobs)
            
            # Rate limiting
            if i < len(self.job_titles) - 1:
                print("\n⏳ Waiting 3 seconds...")
                time.sleep(3)
        
        # Remove duplicates
        unique_jobs = []
        seen_urls = set()
        
        for job in all_jobs:
            if job['job_url'] and job['job_url'] not in seen_urls:
                seen_urls.add(job['job_url'])
                unique_jobs.append(job)
            elif not job['job_url']:
                unique_jobs.append(job)
        
        self.all_jobs = unique_jobs
        
        print(f"\n{'='*60}")
        print(f"SCRAPING COMPLETE!")
        print(f"Total jobs found: {len(all_jobs)}")
        print(f"Unique jobs: {len(unique_jobs)}")
        print(f"{'='*60}")
        
        return unique_jobs
    
    def save_to_csv(self, filename=None):
        """Save jobs to CSV"""
        if not filename:
            filename = f"schoolspring_jobs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        if not self.all_jobs:
            print("\nNo jobs found to save")
            return None
        
        df = pd.DataFrame(self.all_jobs)
        df.to_csv(filename, index=False, encoding='utf-8')
        
        print(f"\n✓ Saved {len(df)} jobs to: {filename}")
        
        # Summary
        print("\nJobs by title keyword:")
        for keyword in self.job_titles:
            count = df['title'].str.contains(keyword, case=False, na=False).sum()
            print(f"  - {keyword}: {count}")
        
        # Top schools
        if 'company' in df.columns:
            print("\nTop schools/districts:")
            top_companies = df['company'].value_counts().head(10)
            for company, count in top_companies.items():
                if company:
                    print(f"  - {company}: {count}")
        
        return filename
    
    def close_driver(self):
        """Close the driver"""
        if self.driver:
            self.driver.quit()
            self.driver = None


def main():
    """Main function"""
    
    print("SchoolSpring Scraper - Working Version")
    print("="*60)
    print("Using correct selectors for job listings\n")
    
    # Ask about getting full details
    get_details = input("Get full job descriptions? (yes/no, default=no): ")
    get_details = get_details.lower() == 'yes'
    
    if get_details:
        print("\nNote: Getting full details will take longer (about 1-2 seconds per job)")
    
    # Create scraper
    scraper = SchoolSpringWorkingScraper()
    
    try:
        # Start browser
        scraper.start_driver()
        
        # Run scraping
        jobs = scraper.run_scraping(get_full_details=get_details)
        
        if jobs:
            # Save results
            scraper.save_to_csv()
        else:
            print("\nNo jobs found to save")
        
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        input("\nPress Enter to close browser...")
        scraper.close_driver()


if __name__ == "__main__":
    main()