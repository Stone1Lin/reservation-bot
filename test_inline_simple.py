#!/usr/bin/env python3
"""
簡化版 Inline 測試
提供更多控制選項和詳細日誌
"""
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.inline_service_improved import InlineServiceImproved
from utils.logger import setup_logger
from loguru import logger


def test_with_details():
    """執行詳細測試"""
    setup_logger()

    print("\n" + "=" * 70)
    print("🔍 Inline.app 反機器人繞過測試")
    print("=" * 70)
    print()
    print("📌 重要提示：")
    print("  1. 本測試將打開瀏覽器窗口（非 headless 模式）")
    print("  2. 請不要關閉瀏覽器窗口，讓程序自動處理")
    print("  3. 如果看到 PerimeterX 驗證頁面，程序會嘗試自動處理")
    print("  4. 整個過程可能需要 1-2 分鐘")
    print()
    print("🎯 測試策略：")
    print("  - 使用 undetected-chromedriver（最佳繞過方案）")
    print("  - 模擬人類滑鼠移動和點擊")
    print("  - 自動處理 'Press & Hold' 按鈕")
    print("  - 增加隨機延遲降低檢測")
    print()

    input("按 Enter 開始測試...")
    print()

    try:
        logger.info("正在初始化 Inline 服務...")
        service = InlineServiceImproved(store_type='taipei_hanlai')

        logger.info("開始檢查可用性...")
        print()

        start_time = time.time()
        availability = service.check_availability()
        elapsed_time = time.time() - start_time

        print()
        print("=" * 70)
        print("📊 測試結果")
        print("=" * 70)
        print(f"⏱️  執行時間：{elapsed_time:.1f} 秒")
        print()

        if availability:
            print(f"✅ 成功！找到 {len(availability)} 個可用時段")
            print()
            for idx, item in enumerate(availability, 1):
                print(f"  {idx}. 日期：{item['date']}")
                print(f"     時段：{', '.join(item['times'])}")
                print(f"     店鋪：{item['store']}")
                print()

            print("🎉 測試通過！undetected-chromedriver 成功繞過了 PerimeterX")

        else:
            print("❌ 測試失敗：未找到可用時段")
            print()
            print("可能的原因：")
            print("  1. 仍被 PerimeterX 阻擋")
            print("  2. 確實沒有可用時段")
            print("  3. 頁面結構已改變")
            print()
            print("建議：")
            print("  - 查看保存的截圖（px_failed_*.png）")
            print("  - 嘗試手動訪問網站確認是否真的有可用時段")
            print("  - 考慮使用 Playwright 版本")

        print("=" * 70)
        print()

        return len(availability) > 0

    except KeyboardInterrupt:
        print("\n\n⚠️  用戶中斷測試")
        return False

    except Exception as e:
        print("\n\n❌ 測試過程中發生錯誤")
        print(f"錯誤訊息：{e}")
        print()
        import traceback
        print("詳細堆疊：")
        print(traceback.format_exc())
        return False


def show_troubleshooting():
    """顯示故障排除建議"""
    print("\n" + "=" * 70)
    print("🔧 故障排除建議")
    print("=" * 70)
    print()
    print("如果測試失敗，請嘗試以下方法：")
    print()
    print("1️⃣  更新 Chrome 和 ChromeDriver：")
    print("   - 確保使用最新版本的 Chrome 瀏覽器")
    print("   - undetected-chromedriver 會自動下載匹配的 ChromeDriver")
    print()
    print("2️⃣  增加等待時間：")
    print("   - 編輯 inline_service_improved.py")
    print("   - 在 _handle_perimeterx_challenge 中增加 max_wait 參數")
    print()
    print("3️⃣  手動協助：")
    print("   - 將測試改為非 headless 模式（已是默認）")
    print("   - 觀察瀏覽器窗口，如果出現驗證，手動完成")
    print()
    print("4️⃣  使用替代方案：")
    print("   - 嘗試 Playwright 版本（services/inline_service_playwright.py）")
    print("   - 考慮 API 逆向工程")
    print()
    print("5️⃣  檢查日誌：")
    print("   - 查看 logs/reservation_bot_*.log")
    print("   - 查看截圖 px_failed_*.png")
    print()
    print("=" * 70)


def main():
    """主函數"""
    import argparse

    parser = argparse.ArgumentParser(
        description="測試 Inline.app 反機器人繞過",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--help-troubleshoot',
        action='store_true',
        help='顯示故障排除建議'
    )

    args = parser.parse_args()

    if args.help_troubleshoot:
        show_troubleshooting()
        return

    success = test_with_details()

    if not success:
        print("\n提示：執行 python test_inline_simple.py --help-troubleshoot 查看故障排除建議")

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
