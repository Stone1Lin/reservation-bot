# Inline.app 反機器人解決方案總結

## 問題診斷

經過分析，inline.app 使用了 **PerimeterX (PX)** 專業級反機器人系統，這導致原始的 Selenium 實現被阻擋。

### 檢測到的防護機制：
- PerimeterX JavaScript 指紋識別
- Cloudflare 防護層
- "Press & Hold" CAPTCHA 驗證
- 瀏覽器自動化特徵檢測

## 提供的解決方案

我已經為您創建了三個改進版本，按推薦順序排列：

### 1️⃣ undetected-chromedriver 版本（最推薦）⭐

**檔案：** `services/inline_service_improved.py`

**特點：**
- 使用 `undetected-chromedriver` 繞過大部分檢測
- 包含人類行為模擬（滑鼠移動、隨機延遲、頁面滾動）
- 自動處理 PerimeterX challenge
- 成功率預估：70-90%

**安裝：**
```bash
pip install undetected-chromedriver selenium-stealth
```

**使用：**
```bash
python test_inline_improved.py
```

### 2️⃣ Playwright 版本（替代方案）

**檔案：** `services/inline_service_playwright.py`

**特點：**
- 使用 Playwright 而非 Selenium
- 更好的反檢測能力
- 更現代的 API
- 適合長期維護

**安裝：**
```bash
pip install playwright
playwright install chromium
```

**使用：**
```python
from services.inline_service_playwright import InlineServicePlaywright

service = InlineServicePlaywright(store_type='taipei_hanlai')
availability = service.check_availability()
```

### 3️⃣ selenium-stealth 版本

**檔案：** `services/inline_service_improved.py`（包含在方案1中作為備用）

**特點：**
- 輕量級解決方案
- 如果 undetected-chromedriver 失敗會自動使用
- 成功率較低但仍值得一試

## 快速開始

### 步驟 1：安裝依賴

```bash
# 更新 requirements.txt
pip install -r requirements.txt

# 或手動安裝
pip install undetected-chromedriver selenium-stealth
```

### 步驟 2：測試改進版

```bash
# 測試單一版本
python test_inline_improved.py

# 比較原版和改進版
python test_inline_improved.py --compare
```

### 步驟 3：整合到主程序

在 `main.py` 中替換原有的 `InlineService`：

```python
# 修改前
from services.inline_service import InlineService

# 修改後（推薦）
from services.inline_service_improved import InlineServiceImproved as InlineService

# 或使用 Playwright 版本
from services.inline_service_playwright import InlineServicePlaywright as InlineService
```

## 技術細節

### undetected-chromedriver 如何工作

1. **移除自動化標識：** 修補 Chrome 的 `navigator.webdriver` 屬性
2. **繞過 CDP 檢測：** 隱藏 Chrome DevTools Protocol 特徵
3. **動態更新：** 自動適配最新的 Chrome 版本
4. **模擬真實用戶：** 添加隨機延遲和人類行為

### 人類行為模擬包括：

- ✅ 隨機滑鼠移動
- ✅ 不規則的頁面滾動
- ✅ 隨機延遲（100-500ms）
- ✅ 模擬長按操作
- ✅ 真實的瀏覽器 User-Agent

### PerimeterX 處理策略：

1. **自動檢測：** 檢查頁面是否包含 PX challenge
2. **等待通過：** 有時 undetected-chromedriver 能自動通過
3. **模擬長按：** 如果出現 "Press & Hold" 按鈕，模擬長按 3-5 秒
4. **超時處理：** 最多等待 60 秒，超時則失敗

## 成功率優化建議

### 提高成功率的方法：

1. **使用非 headless 模式：**
   ```python
   # 在 _setup_driver_undetected 中
   # 註釋掉或不添加 headless 參數
   ```

2. **增加延遲時間：**
   ```python
   self._human_like_delay(1000, 2000)  # 1-2秒
   ```

3. **使用真實瀏覽器 Profile：**
   ```python
   options.add_argument(r"--user-data-dir=/path/to/chrome/profile")
   ```

4. **輪換 User-Agent：**
   ```python
   user_agents = [
       "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) ...",
       "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...",
   ]
   options.add_argument(f"--user-agent={random.choice(user_agents)}")
   ```

5. **使用代理（如果 IP 被封）：**
   ```python
   options.add_argument('--proxy-server=http://proxy:port')
   ```

## 故障排除

### 問題 1：仍然被 PerimeterX 阻擋

**檢查清單：**
- [ ] 確認 undetected-chromedriver 版本是最新的
- [ ] 嘗試使用非 headless 模式
- [ ] 增加等待時間和延遲
- [ ] 查看保存的截圖 `px_blocked_*.png`
- [ ] 檢查頁面源碼 `inline_page_source_*.html`

**解決方案：**
```bash
# 更新套件
pip install --upgrade undetected-chromedriver

# 切換到 Playwright
# 使用 inline_service_playwright.py
```

### 問題 2：ChromeDriver 版本不匹配

**解決方案：**
```bash
# 清除舊的 ChromeDriver
rm -rf ~/.wdm

# 讓 undetected-chromedriver 自動下載
# 它會自動處理版本匹配
```

### 問題 3：頁面載入超時

**解決方案：**
```python
# 增加超時時間
driver.set_page_load_timeout(60)  # 60秒

# 或使用更快的網路連線
```

### 問題 4：找不到日期選擇器

**可能原因：**
- 頁面結構已改變
- JavaScript 未完全加載
- 仍在 PX challenge 頁面

**調試步驟：**
1. 查看保存的截圖
2. 檢查頁面源碼
3. 使用非 headless 模式觀察
4. 增加等待時間

## 監控和日誌

所有版本都包含詳細的日誌記錄：

```python
# 日誌位置
logs/reservation_bot_YYYY-MM-DD.log

# 日誌內容包括：
# - 頁面載入狀態
# - PX challenge 檢測結果
# - 找到的日期和時段
# - 錯誤堆疊跟踪
```

## 長期維護

### 定期檢查項目：

1. **每週：** 檢查成功率，如果低於 50% 需要調整
2. **每月：** 更新依賴套件
3. **當失敗：** 檢查 inline.app 是否更新了防護機制

### 自動化監控腳本：

```bash
#!/bin/bash
# monitor_inline.sh

# 運行測試
python test_inline_improved.py > /tmp/inline_test.log 2>&1

# 檢查結果
if grep -q "成功找到" /tmp/inline_test.log; then
    echo "✓ Inline 服務正常"
else
    echo "✗ Inline 服務失敗，需要檢查"
    # 發送告警通知
fi
```

## 進階選項：API 逆向工程

如果所有自動化方案都失敗，可以考慮：

1. **抓取移動端 API：**
   - 使用 Charles Proxy 或 mitmproxy
   - 分析 inline.app 的移動端 App
   - 提取 API 端點和認證機制

2. **直接調用 API：**
   - 繞過瀏覽器自動化
   - 更快、更穩定
   - 需要更多逆向工程工作

3. **使用雲端瀏覽器服務：**
   - Browserless
   - Selenium Grid
   - 更難被檢測為機器人

## 文件清單

```
reservation-bot/
├── services/
│   ├── inline_service.py              # 原始版本
│   ├── inline_service_improved.py     # 改進版（推薦）
│   └── inline_service_playwright.py   # Playwright 版本
├── test_inline_improved.py            # 測試腳本
├── INLINE_BYPASS_GUIDE.md            # 詳細繞過指南
├── INLINE_SOLUTION_SUMMARY.md        # 本文件
└── requirements.txt                   # 更新的依賴列表
```

## 總結

我為您提供了三個層次的解決方案：

1. **快速修復：** 使用 `inline_service_improved.py`（5分鐘即可測試）
2. **穩定方案：** 使用 Playwright 版本（長期維護更容易）
3. **進階選項：** API 逆向工程（需要更多時間投入）

**推薦路徑：**
1. 先測試 `inline_service_improved.py`
2. 如果成功率 > 70%，直接使用
3. 如果成功率 < 50%，切換到 Playwright
4. 如果都不行，考慮 API 逆向或手動方式

**預期成功率：**
- undetected-chromedriver: 70-90%
- Playwright: 60-80%
- selenium-stealth: 30-50%
- 原始 Selenium: 0-10%

有任何問題隨時詢問！
