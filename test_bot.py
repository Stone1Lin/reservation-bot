"""
測試腳本 - 驗證重構後的架構
"""
import sys
import os
from loguru import logger

# 添加專案根目錄到 Python 路徑
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from utils.logger import setup_logger
from services.feastogether_service import FeastogetherService
from services.eztable_service import EzTableService
from services.taiping_mountain_service import TaipingMountainService


def test_config():
    """測試配置加載"""
    logger.info("測試配置加載...")
    try:
        logger.info(f"Discord Webhook URL: {'已設置' if settings.discord_webhook_url else '未設置'}")
        logger.info(f"饗饗 Store ID: {settings.feastogether_store_id}")
        logger.info(f"ezTable Restaurant ID: {settings.eztable_restaurant_id}")
        logger.info(f"太平山 URL: {settings.taiping_mountain_url}")
        logger.info("配置加載測試通過 ✓")
        return True
    except Exception as e:
        logger.error(f"配置加載測試失敗: {e}")
        return False


def test_feastogether_service():
    """測試饗饗服務"""
    logger.info("測試饗饗服務...")
    try:
        service = FeastogetherService("新莊饗饗")
        logger.info(f"服務名稱: {service.service_name}")
        logger.info(f"Store ID: {service.store_id}")
        logger.info("饗饗服務測試通過 ✓")
        return True
    except Exception as e:
        logger.error(f"饗饗服務測試失敗: {e}")
        return False


def test_eztable_service():
    """測試 ezTable 服務"""
    logger.info("測試 ezTable 服務...")
    try:
        service = EzTableService("島語自助餐廳")
        logger.info(f"服務名稱: {service.service_name}")
        logger.info(f"Restaurant ID: {service.restaurant_id}")
        logger.info("ezTable 服務測試通過 ✓")
        return True
    except Exception as e:
        logger.error(f"ezTable 服務測試失敗: {e}")
        return False


def test_taiping_mountain_service():
    """測試太平山服務"""
    logger.info("測試太平山服務...")
    try:
        service = TaipingMountainService()
        logger.info(f"服務名稱: {service.service_name}")
        logger.info(f"URL: {service.url}")
        logger.info(f"房型: {service.room_type}")
        logger.info("太平山服務測試通過 ✓")
        return True
    except Exception as e:
        logger.error(f"太平山服務測試失敗: {e}")
        return False


def test_imports():
    """測試所有模組導入"""
    logger.info("測試模組導入...")
    try:
        # 測試工具模組
        from utils.helpers import transfer_date, format_time_list
        from utils.notifications import notification_service
        
        # 測試配置
        from config import RESTAURANT_CONFIGS, DINING_PERIODS
        
        logger.info("所有模組導入成功 ✓")
        return True
    except Exception as e:
        logger.error(f"模組導入測試失敗: {e}")
        return False


def main():
    """主測試函數"""
    setup_logger()
    logger.info("開始架構測試...")
    
    tests = [
        ("模組導入", test_imports),
        ("配置加載", test_config),
        ("饗饗服務", test_feastogether_service),
        ("ezTable 服務", test_eztable_service),
        ("太平山服務", test_taiping_mountain_service),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*50}")
        logger.info(f"執行測試: {test_name}")
        logger.info(f"{'='*50}")
        
        if test_func():
            passed += 1
        else:
            logger.error(f"測試失敗: {test_name}")
    
    logger.info(f"\n{'='*50}")
    logger.info(f"測試結果: {passed}/{total} 通過")
    logger.info(f"{'='*50}")
    
    if passed == total:
        logger.success("所有測試通過！架構重構成功 ✓")
        return True
    else:
        logger.error("部分測試失敗，請檢查錯誤信息")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 