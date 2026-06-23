# Inline.app 反機器人繞過指南

## 問題分析

Inline.app 使用了以下防護機制：

1. **PerimeterX (PX)** - 企業級反機器人系統
   - JavaScript 指紋識別
   - 行為分析
   - 瀏覽器特徵檢測
   - CAPTCHA 驗證

2. **Cloudflare** - DDoS 防護
   - Challenge 頁面
   - JavaScript 驗證

## 繞過方案

### 方案 1：undetected-chromedriver（推薦）⭐

**優點：**
- 最有效的繞過方案
- 自動更新 ChromeDriver
- 修補了大部分 Selenium 特徵
- 成功率高（約 80-90%）

**安裝：**
```bash
pip install undetected-chromedriver
```

**使用：**
已在 `services/inline_service_improved.py` 中實現

### 方案 2：selenium-stealth

**優點：**
- 輕量級
- 易於集成
- 修補常見的 webdriver 檢測

**缺點：**
- 對 PerimeterX 的效果較差
- 需要配合其他技術使用

**安裝：**
```bash
pip install selenium-stealth
```

### 方案 3：Playwright（替代方案）

**優點：**
- 更現代的自動化工具
- 更好的反檢測能力
- 支援更多瀏覽器

**安裝：**
```bash
pip install playwright
playwright install chromium
```

**示例代碼：**
```python
from playwright.sync_api import sync_playwright

def check_with_playwright():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            viewport={'width': 1920, 'height': 1080},
            locale='zh-TW'
        )
        page = context.new_page()

        # 模擬真實用戶行為
        page.goto('https://inline.app/booking/...', wait_until='networkidle')

        # 檢查是否有 PX challenge
        if 'perimeterx' in page.content().lower():
            print("偵測到 PerimeterX")
            # 等待自動通過或手動處理
            page.wait_for_timeout(5000)

        # 繼續你的邏輯...
        browser.close()
```

### 方案 4：使用真實瀏覽器 Profile

**優點：**
- 使用已登入的瀏覽器 session
- Cookie 和歷史記錄使其看起來更真實

**實現：**
```python
chrome_options = uc.ChromeOptions()
chrome_options.add_argument(r"--user-data-dir=/Users/yourname/Library/Application Support/Google/Chrome")
chrome_options.add_argument(r"--profile-directory=Default")
```

### 方案 5：使用代理和延遲請求

**優點：**
- 避免 IP 被封鎖
- 模擬真實用戶行為

**實現：**
```python
# 使用住宅代理
chrome_options.add_argument('--proxy-server=http://proxy:port')

# 添加隨機延遲
import random
time.sleep(random.uniform(2, 5))
```

### 方案 6：API 逆向工程（高級）

如果 inline.app 有移動端 App，可以嘗試：

1. 抓取移動端 API 請求
2. 分析認證機制
3. 直接調用 API（不使用 Selenium）

**工具：**
- Charles Proxy / Burp Suite - 抓包
- mitmproxy - 中間人代理
- Frida - 動態分析

**示例流程：**
```bash
# 使用 Charles 抓取 inline.app 的 API 請求
# 分析請求頭、認證 token、簽名算法
# 使用 Python requests 直接調用
```

## 最佳實踐組合策略

### 策略 A：穩定優先（推薦給生產環境）

```python
# 1. 使用 undetected-chromedriver
# 2. 添加隨機延遲
# 3. 模擬人類行為（滑鼠移動、滾動）
# 4. 使用真實的瀏覽器 profile
# 5. 定期輪換 User-Agent
```

### 策略 B：速度優先（適合測試）

```python
# 1. API 逆向（如果可行）
# 2. 使用快速代理
# 3. 並發請求（小心不要觸發限流）
```

### 策略 C：成本優先（免費方案）

```python
# 1. undetected-chromedriver
# 2. 本地 ChromeDriver
# 3. 手動處理 CAPTCHA（如果出現）
```

## 實際測試步驟

### 1. 安裝必要套件

```bash
# 安裝改進版所需的套件
pip install undetected-chromedriver selenium-stealth

# 可選：安裝 Playwright
pip install playwright
playwright install chromium
```

### 2. 測試基本訪問

```bash
# 使用改進版服務測試
python test_inline_improved.py
```

### 3. 監控成功率

建議記錄：
- 成功訪問次數
- 被 PX 阻擋次數
- 平均響應時間
- 錯誤類型

### 4. 調整策略

根據測試結果：
- 如果成功率 < 50%: 考慮使用 Playwright 或 API 逆向
- 如果成功率 50-80%: 增加延遲、改善人類行為模擬
- 如果成功率 > 80%: 當前方案可行

## 長期維護建議

1. **定期更新依賴**
   ```bash
   pip install --upgrade undetected-chromedriver selenium
   ```

2. **監控網站變化**
   - inline.app 可能更新防護機制
   - 保存每次請求的頁面快照
   - 設置告警機制

3. **備用方案**
   - 準備多個繞過策略
   - 如果一個失敗，自動切換到另一個

4. **合規使用**
   - 控制請求頻率
   - 遵守 robots.txt
   - 不要進行惡意操作

## PerimeterX 特定繞過技巧

### 技巧 1：Cookie 持久化

```python
import pickle

# 第一次成功後保存 cookies
cookies = driver.get_cookies()
pickle.dump(cookies, open("cookies.pkl", "wb"))

# 之後訪問時載入 cookies
cookies = pickle.load(open("cookies.pkl", "rb"))
for cookie in cookies:
    driver.add_cookie(cookie)
```

### 技巧 2：等待自動通過

PerimeterX 有時會進行後台驗證，等待即可通過：

```python
def wait_for_px_challenge(driver, max_wait=60):
    start_time = time.time()
    while time.time() - start_time < max_wait:
        if 'perimeterx' not in driver.page_source.lower():
            return True
        time.sleep(2)
    return False
```

### 技巧 3：Canvas 指紋隨機化

某些高級工具可以隨機化 Canvas 指紋：

```python
# 使用 undetected-chromedriver 時自動處理
# 或手動注入 JavaScript 修改 Canvas API
```

## 故障排除

### 問題 1：仍然被 PerimeterX 阻擋

**解決方案：**
- 檢查 ChromeDriver 版本是否最新
- 嘗試使用非 headless 模式
- 增加延遲時間
- 使用真實瀏覽器 profile

### 問題 2："Press & Hold" 按鈕無法點擊

**解決方案：**
```python
# 使用 ActionChains 模擬長按
from selenium.webdriver.common.action_chains import ActionChains

button = driver.find_element(By.CSS_SELECTOR, ".px-captcha-error-button")
actions = ActionChains(driver)
actions.click_and_hold(button)
time.sleep(5)  # 長按 5 秒
actions.release()
actions.perform()
```

### 問題 3：頁面載入超時

**解決方案：**
- 增加 page_load_timeout
- 檢查網路連線
- 使用更快的代理

## 成功指標

良好的繞過方案應該達到：

- ✅ 成功率 > 80%
- ✅ 平均載入時間 < 15 秒
- ✅ 不需要人工介入
- ✅ 穩定運行 > 100 次請求
- ✅ 不會導致 IP 被封鎖

## 相關資源

- [undetected-chromedriver GitHub](https://github.com/ultrafunkamsterdam/undetected-chromedriver)
- [selenium-stealth GitHub](https://github.com/diprajpatra/selenium-stealth)
- [Playwright 文檔](https://playwright.dev/python/)
- [PerimeterX 技術文檔](https://www.perimeterx.com/)（了解防護機制）
