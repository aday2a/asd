import os
import time
import random
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains

# --- إعدادات المكتبات ---
# No need for manual pip install here if the environment is set up,
# but kept for safety if running in a fresh container.
try:
    from selenium import webdriver
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "selenium", "-q"])

# --- إعدادات المتصفح (مُحسّنة لـ Cloud Shell) ---
options = Options()
options.add_argument('--headless=new')          # تشغيل بدون واجهة رسومية
options.add_argument('--no-sandbox')            # ضروري جداً في Cloud Shell (بيئة Root)
options.add_argument('--disable-dev-shm-usage') # استخدام /tmp بدلاً من /dev/shm الصغير
options.add_argument('--disable-gpu')           # تعطيل GPU لتجنب الأخطاء في الخادم
options.add_argument('--disable-blink-features=AutomationControlled')
options.add_argument('--disable-features=VizDisplayCompositor')
options.add_argument('--disable-software-rasterizer')
# تحديث الـ User-Agent ليحاكي نسخة Chrome الحديثة (158)
options.add_argument(f'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.8127.107 Safari/537.36')

# ملاحظة: Selenium Manager سيتولى البحث عن Chrome تلقائياً في النظام
# لا حاجة لتحديد binary_location إلا إذا كانت نسخة Chrome مدمجة في مسار غريب
# options.binary_location = '/usr/bin/google-chrome' # اختياري، Selenium Manager يكتشفها

# --- المتغيرات ---
input_file = 'emails.txt'
success_file = 'success.txt'
failed_file = 'failed.txt'
base_url = 'https://accounts.google.com/signin/v2/identifier'

GREEN = '\033[92m'
RED = '\033[91m'
RESET = '\033[0m'
YELLOW = '\033[93m'

def clear_cookies_and_refresh(driver):
    try:
        driver.delete_all_cookies()
        driver.get(base_url)
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "identifierId")))
        time.sleep(random.uniform(1, 2))
    except Exception as e:
        print(f"Refresh Error: {e}")

def human_like_click(driver, element):
    actions = ActionChains(driver)
    actions.move_to_element(element)
    time.sleep(random.uniform(0.5, 1.2))
    actions.click()
    actions.perform()

def check_account_status_by_url_comparison(driver, url_before):
    current_url = driver.current_url
    if 'identifier' in current_url:
        return False, "Failed: URL still contains 'identifier' (Same Page)"
    return True, "Success: URL changed (No 'identifier' found)"

def check_emails():
    if not os.path.exists(input_file):
        print(f"{RED}Error: file {input_file} does not exist.{RESET}")
        return

    with open(input_file, 'r', encoding='utf-8') as f:
        emails = [line.strip() for line in f if line.strip()]

    if not emails:
        print("No emails found.")
        return

    print(f"Start checking {len(emails)} emails...")

    driver = None
    try:
        # --- استخدام Selenium Manager تلقائياً ---
        # هذه السطر يحل مشكلة عدم تطابق النسخ وتنزيل driver تلقائياً
        driver = webdriver.Chrome(options=options)
       
        driver.set_page_load_timeout(30)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
       
        with open(success_file, 'w', encoding='utf-8') as success_log, \
             open(failed_file, 'w', encoding='utf-8') as failed_log:

            for index, email in enumerate(emails):
                try:
                    print(f"\n[{index + 1}/{len(emails)}] Checking: {email}")
                   
                    clear_cookies_and_refresh(driver)
                   
                    url_before = driver.current_url

                    try:
                        identifier_input = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.ID, "identifierId"))
                        )
                    except:
                        print(f"{YELLOW}Warning: Input field not found.{RESET}")
                        failed_log.write(email + '\n')
                        failed_log.flush()
                        continue

                    driver.execute_script("arguments[0].value = '';", identifier_input)
                    identifier_input.send_keys(email)
                    time.sleep(random.uniform(0.8, 1.5))
                   
                    next_button = None
                    try:
                        next_button = WebDriverWait(driver, 10).until(
                            EC.element_to_be_clickable((By.ID, "identifierNext"))
                        )
                    except:
                        next_button = WebDriverWait(driver, 5).until(
                            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[jsname='identifierNext']"))
                        )

                    if next_button:
                        human_like_click(driver, next_button)
                   
                    time.sleep(random.uniform(4, 7))
                   
                    is_valid, reason = check_account_status_by_url_comparison(driver, url_before)
                   
                    if is_valid:
                        print(f"{GREEN}✓ [SUCCESS] {email} | {reason}{RESET}")
                        success_log.write(email + '\n')
                        success_log.flush()
                    else:
                        print(f"{RED}✗ [FAILED] {email} | {reason}{RESET}")
                        failed_log.write(email + '\n')
                        failed_log.flush()
                   
                except Exception as e:
                    print(f"[Error] {email} - {str(e)}")
                    failed_log.write(email + '\n')
                    failed_log.flush()

    except Exception as e:
        print(f"{RED}Browser Error: {e}{RESET}")
    finally:
        if driver:
            driver.quit()
        print("\n--- Finished ---")

if __name__ == "__main__":
    check_emails()
