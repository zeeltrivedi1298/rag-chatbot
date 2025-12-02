from crawl4ai import AsyncWebCrawler
import json
import asyncio
import re
from urllib.parse import urljoin
from playwright.async_api import async_playwright

CUSTOMER_URL = "https://www.samsara.com/customers"

# scraping the full story text of individual story link
# using crawl4ai to scrape the full story text
async def get_story_text(crawler: AsyncWebCrawler, story_link: str) -> str:
    if not story_link.startswith('http'):
        story_link = f"https://www.samsara.com{story_link}"

    result = await crawler.arun(url=story_link)
    content = result.markdown if result.markdown else result.text_content
    return content.strip() if content else "story content not found."

# loaading the customer stories page
# clicking the more stories button until all stories are loaded and button is not found
# scraping the stories from the customer page
# saving the data to a json file
async def scrape_customer_stories(url: str) -> list:
    try:
        print("Loading page")
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            await page.goto(url, wait_until='load', timeout=30000)
            await asyncio.sleep(3)
            max_clicks = 20

            for click_num in range(max_clicks):
                try:
                    button_selectors = 'text=More stories +'
                    button = page.locator(button_selectors).first
                    if await button.is_visible(timeout=1000):
                        await button.scroll_into_view_if_needed()
                        await asyncio.sleep(0.5)
                        await button.click()
                        print(f"click {click_num + 1}")
                        await asyncio.sleep(2.5)
                    else:
                        print("Button not found. All stories loaded.")
                        break
                            
                except Exception as e:
                    print(f"error clicking button: {e}")
                    break
            #Fetches HTML content after loading all storiesq
            html_content = await page.content()
            story_links = []
            if html_content:

                pattern = r'href=["\']([^"\']*\/customers\/[^"\']*)["\']'
                matches = re.findall(pattern, html_content, re.IGNORECASE)
                all_matches = set(matches)

                for href in all_matches:
                    if href in ['/customers', '/customers/', url]:
                        continue
                    full_url = urljoin(url, href)
                    # Only add if it's a valid story URL or not the main page or contains /customers/
                    if full_url not in story_links and full_url != url and '/customers/' in full_url:
                        story_links.append(full_url)
                            
            await browser.close()
        
        # Crawling each story link using Crawl4AI
        data = []
        async with AsyncWebCrawler(verbose=True) as crawler:
            for i, link in enumerate(story_links):
                try:
                    print(f"Processing link {link}")
                    full_text = await get_story_text(crawler, link)
                    
                    # Extract title from the link
                    title = link.split('/')[-1].replace('-', ' ').title() if '/' in link else f"Story {i+1}"
                    
                    # Trying to match title in the text
                    # getting text until the new line or the end of the text
                    title_match = re.search(r'#\s+(.+?)(?:\n|$)', full_text)
                    if title_match:
                        title = title_match.group(1).strip()
                    
                    data.append({
                        "title": title,
                        "link": link,
                        "text": full_text
                    })
                    
                    await asyncio.sleep(0.5)
                    
                except Exception as e:
                    print(f"Error processing link: {e}")
                    continue

            # Saving to customer_data.json
            with open('customer_data.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
            
            print(f"\nFinished scraping. Total stories scraped: {len(data)}")
            return data

    except Exception as e:
        print(f"Error during scraping: {e}")
        return []

if __name__ == '__main__':
    # starting the scraping
    print("Starting scraping..")
    stories = asyncio.run(scrape_customer_stories(CUSTOMER_URL))
    print("Scraping finished..")