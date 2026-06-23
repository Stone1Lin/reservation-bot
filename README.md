# 訂位機器人 (Reservation Bot)

一個智能的餐廳訂位檢查和通知系統，支持多個訂位平台。

## 功能特色

- 🍽️ **多平台支持**：支持饗饗、ezTable、太平山等多個訂位平台
- 🔔 **智能通知**：自動發送 LINE 通知，及時獲取可用時段信息
- 📊 **統一管理**：模組化架構，易於維護和擴展
- 🛡️ **錯誤處理**：完善的錯誤處理和日誌記錄
- ⚙️ **配置靈活**：支持環境變數配置，保護敏感信息

## 支持的平台

1. **饗饗 (Feastogether)**
   - 新莊饗饗
   - 天母旭集
   - 支持午餐、晚餐時段

2. **ezTable**
   - 島語自助餐廳
   - 支持多種用餐時段

3. **太平山**
   - 太平山莊住宿
   - 支持多種房型

## 安裝與設置

### 1. 克隆專案

```bash
git clone <repository-url>
cd reservation-bot
```

### 2. 安裝依賴

```bash
pip install -r requirements.txt
```

### 3. 配置環境變數

複製 `env.example` 為 `.env` 並填入您的配置：

```bash
cp env.example .env
```

編輯 `.env` 文件：

```env
# LINE 通知配置
LINE_NOTIFY_TOKEN=your_line_notify_token_here

# 饗饗訂位配置
FEASTOGETHER_PHONE=your_phone_number
FEASTOGETHER_PASSWORD=your_password

# 其他配置...
```

### 4. 獲取 LINE Notify 權杖

1. 前往 [LINE Notify](https://notify-bot.line.me/)
2. 登入您的 LINE 帳號
3. 點擊「發行權杖」
4. 選擇通知對象（可以是自己）
5. 複製權杖並填入 `.env` 文件

## 使用方法

### 檢查所有服務

```bash
python main.py
```

### 檢查特定服務

```bash
# 檢查饗饗
python main.py --service feastogether

# 檢查特定餐廳
python main.py --service feastogether --restaurant "新莊饗饗"

# 檢查 ezTable
python main.py --service eztable

# 檢查太平山
python main.py --service taiping_mountain
```

### 不發送通知

```bash
python main.py --no-notification
```

## 專案架構

```
reservation-bot/
├── config.py                 # 配置管理
├── main.py                   # 主程序入口
├── requirements.txt          # 依賴包列表
├── env.example              # 環境變數範例
├── README.md                # 說明文件
├── utils/                   # 工具模組
│   ├── __init__.py
│   ├── logger.py            # 日誌管理
│   ├── notifications.py     # 通知服務
│   └── helpers.py           # 輔助函數
└── services/                # 服務模組
    ├── __init__.py
    ├── base_service.py      # 基礎服務類
    ├── feastogether_service.py  # 饗饗服務
    ├── eztable_service.py   # ezTable 服務
    └── taiping_mountain_service.py  # 太平山服務
```

## 架構設計

### 1. 模組化設計

- **配置管理**：使用 Pydantic 進行配置驗證和管理
- **服務層**：每個訂位平台都有獨立的服務類
- **工具層**：共用的工具函數和服務
- **日誌系統**：統一的日誌記錄和管理

### 2. 繼承結構

```
BaseReservationService (抽象基類)
├── FeastogetherService
├── EzTableService
└── TaipingMountainService
```

### 3. 依賴注入

- 配置通過環境變數注入
- 服務通過依賴注入進行管理
- 通知服務統一管理

## 開發指南

### 添加新的訂位服務

1. 在 `services/` 目錄下創建新的服務類
2. 繼承 `BaseReservationService`
3. 實現 `check_availability()` 和 `make_reservation()` 方法
4. 在 `main.py` 中註冊新服務

### 添加新的通知方式

1. 在 `utils/notifications.py` 中添加新的通知類
2. 實現通知接口
3. 在配置中添加相關設置

## 故障排除

### 常見問題

1. **LINE 通知失敗**
   - 檢查 LINE_NOTIFY_TOKEN 是否正確
   - 確認權杖是否有效

2. **饗饗登入失敗**
   - 檢查手機號碼和密碼是否正確
   - 確認帳號狀態

3. **太平山驗證碼識別失敗**
   - 安裝 Tesseract OCR
   - 檢查圖片質量

### 日誌查看

日誌文件保存在 `logs/` 目錄下，按日期分割：

```bash
tail -f logs/reservation_bot_2024-01-01.log
```

## 貢獻指南

1. Fork 專案
2. 創建功能分支
3. 提交變更
4. 發起 Pull Request

## 授權

本專案僅供個人使用，請遵守相關網站的使用條款。

## 免責聲明

本工具僅用於檢查訂位可用性，請勿用於惡意用途。使用者需自行承擔使用風險。
