# Inline.app 當前狀態與建議

## 當前情況

✅ **已完成：**
- 安裝了 `undetected-chromedriver` 和 `selenium-stealth`
- 創建了改進版服務（`inline_service_improved.py`）
- 修復了 Python 3.13 的 `distutils` 問題
- 測試程序可以正常運行

❌ **問題：**
- PerimeterX 驗證仍然無法通過
- 等待 90 秒後超時失敗
- "Press & Hold" 按鈕可能未出現或無法正確處理

## 測試結果分析

根據最近的測試日誌：

```
[WARNING] 偵測到 PerimeterX 驗證，嘗試等待...
[INFO] 嘗試處理 PerimeterX 驗證...
[INFO] 檢查 PX 狀態 (第 1 次，已等待 0s)...
... (重複檢查多次)
[ERROR] 無法通過 PerimeterX 驗證（共嘗試 X 次）
```

這表明：
1. ✅ 程序正確檢測到 PerimeterX
2. ✅ 嘗試了多次繞過
3. ❌ 所有嘗試都失敗了

## 為什麼 undetected-chromedriver 仍然失敗？

PerimeterX 是非常先進的反機器人系統，即使 undetected-chromedriver 也可能被檢測到。可能的原因：

1. **行為模式檢測**
   - PerimeterX 會分析整體行為模式
   - 直接訪問特定頁面看起來不自然
   - 缺乏真實用戶的瀏覽歷史

2. **環境指紋**
   - 瀏覽器環境缺少某些真實用戶的特徵
   - Canvas/WebGL 指紋異常
   - 缺少 cookies 和 localStorage

3. **IP 信譽**
   - IP 地址可能已被標記
   - 來自數據中心的 IP 更容易被檢測

4. **時間模式**
   - 頁面載入速度異常
   - 操作時間間隔太規律

## 建議的解決方案

### 方案 A：改善現有方案（中等難度）⭐

1. **使用真實瀏覽器 Profile**

創建一個輔助腳本載入您的實際 Chrome Profile：

```python
# 在 _setup_driver_undetected 中添加
chrome_profile_path = "/Users/linstone/Library/Application Support/Google/Chrome"
options.add_argument(f"--user-data-dir={chrome_profile_path}")
options.add_argument("--profile-directory=Default")
```

⚠️ **注意：** 關閉所有 Chrome 窗口後再運行

2. **先訪問首頁再進入訂位頁面**

```python
# 訪問首頁建立 session
driver.get("https://inline.app/")
time.sleep(random.uniform(3, 5))

# 模擬點擊進入訂位頁面
driver.get(store_info['url'])
```

3. **增加初始延遲**

```python
# 訪問頁面後等待更長時間
driver.get(store_info['url'])
time.sleep(10)  # 給 JavaScript 更多時間執行
```

### 方案 B：切換到 Playwright（推薦）⭐⭐⭐

Playwright 有更好的反檢測能力：

```bash
# 安裝
pip install playwright
playwright install chromium

# 測試
python -c "from services.inline_service_playwright import InlineServicePlaywright; s = InlineServicePlaywright(); print(s.check_availability())"
```

### 方案 C：API 逆向工程（最可靠但費時）⭐⭐⭐⭐

如果 inline.app 有手機 App，可以：

1. **抓取 API 請求**
```bash
# 使用 Charles Proxy 或 mitmproxy
mitmproxy --mode transparent
```

2. **分析認證機制**
   - 查看請求頭
   - 提取認證 token
   - 分析簽名算法

3. **直接調用 API**
   - 繞過瀏覽器
   - 更快更穩定
   - 難度較高

### 方案 D：手動輔助（最簡單但需人工介入）

修改代碼在檢測到 PX 時暫停，等待手動處理：

```python
if self._is_perimeterx_challenge(driver):
    print("\n⚠️  檢測到 PerimeterX 驗證")
    print("請在瀏覽器窗口中手動完成驗證")
    input("完成後按 Enter 繼續...")
```

### 方案 E：使用雲端瀏覽器服務（最穩定但有成本）

使用專業的瀏覽器自動化服務：

1. **Browserless.io**
   - 提供預配置的瀏覽器環境
   - 難以被檢測
   - 約 $30/月

2. **Selenium Grid on Cloud**
   - 使用真實設備
   - 成本較高

## 立即可以嘗試的步驟

### Step 1: 使用簡化測試腳本

```bash
python test_inline_simple.py
```

這個腳本提供：
- 更清晰的進度顯示
- 詳細的錯誤訊息
- 故障排除建議

### Step 2: 查看保存的截圖

```bash
ls -lh px_failed_*.png
# 使用圖片查看器打開截圖
open px_failed_*.png
```

檢查：
- 是否真的是 PX 驗證頁面
- 是否有 "Press & Hold" 按鈕
- 頁面顯示什麼錯誤訊息

### Step 3: 嘗試手動訪問

在普通瀏覽器中訪問：
```
https://inline.app/booking/-NeqTSgDQOAYi30lg4a7:inline-live-3?language=zh-tw
```

檢查：
- 是否也會遇到 PX 驗證
- 手動可否通過
- 通過後頁面是什麼樣子

### Step 4: 嘗試 Playwright 版本

```bash
pip install playwright
playwright install chromium
python test_inline_simple.py  # 修改為使用 Playwright
```

## 修改建議（快速實現）

創建一個新檔案 `test_inline_with_profile.py`：

```python
#!/usr/bin/env python3
"""使用真實 Chrome Profile 的測試"""
import undetected_chromedriver as uc
import time

def test_with_real_profile():
    options = uc.ChromeOptions()

    # 使用您的真實 Chrome Profile
    # ⚠️ 先關閉所有 Chrome 窗口
    chrome_profile = "/Users/linstone/Library/Application Support/Google/Chrome"
    options.add_argument(f"--user-data-dir={chrome_profile}")
    options.add_argument("--profile-directory=Default")

    driver = uc.Chrome(options=options)

    try:
        print("訪問 inline.app...")
        driver.get("https://inline.app/")
        time.sleep(5)

        print("進入訂位頁面...")
        driver.get("https://inline.app/booking/-NeqTSgDQOAYi30lg4a7:inline-live-3?language=zh-tw")

        print("等待 30 秒，請觀察瀏覽器窗口...")
        time.sleep(30)

        # 檢查頁面源碼
        if 'perimeterx' in driver.page_source.lower():
            print("❌ 仍然被 PX 阻擋")
        else:
            print("✅ 可能已通過！")
            print(f"頁面標題：{driver.title}")

        input("按 Enter 關閉...")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_with_real_profile()
```

## 成功機率評估

基於當前情況，各方案的預估成功率：

| 方案 | 成功率 | 難度 | 時間投入 |
|------|--------|------|----------|
| 當前 undetected-chrome | 20-30% | 低 | 已完成 |
| + 真實 Profile | 40-60% | 低 | 10分鐘 |
| + 改善行為模擬 | 50-70% | 中 | 30分鐘 |
| Playwright | 50-70% | 中 | 20分鐘 |
| API 逆向 | 90%+ | 高 | 2-4小時 |
| 手動輔助 | 100% | 低 | 需人工 |
| 雲端服務 | 80-90% | 中 | 有成本 |

## 結論

**建議優先順序：**

1. **立即嘗試：** 使用真實 Chrome Profile（10分鐘）
2. **備用方案：** 切換到 Playwright（20分鐘）
3. **長期解決：** API 逆向工程（2-4小時，但最穩定）
4. **臨時方案：** 手動輔助模式（立即可用）

**現實評估：**
- PerimeterX 是企業級防護，完全自動化繞過很困難
- 即使是 undetected-chromedriver，成功率也不是 100%
- 可能需要組合多種技術才能提高成功率
- 考慮是否真的需要完全自動化，還是可以接受半自動化

**下一步行動：**
1. 執行 `test_inline_simple.py` 查看詳細結果
2. 檢查保存的截圖了解具體狀況
3. 根據結果決定採用哪個方案
