#!/usr/bin/env python3
"""
測試 Inline 服務
"""
import sys
import os

# 添加項目根目錄到 Python 路徑
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.inline_service import InlineService
from utils.logger import setup_logger
from loguru import logger

def test_inline_service():
    """測試 Inline 服務"""
    setup_logger()

    logger.info("開始測試 Inline 服務")

    # 測試台北漢來店
    logger.info("=" * 50)
    logger.info("測試台北漢來店")
    logger.info("=" * 50)

    taipei_service = InlineService(store_type="taipei_hanlai")
    taipei_results = taipei_service.check_availability()

    logger.info(f"台北漢來店找到 {len(taipei_results)} 個可用時段")
    for result in taipei_results[:5]:  # 只顯示前5個結果
        logger.info(f"日期：{result.get('date')} - 時間：{result.get('times')} - {result.get('additional_info')}")

    # 測試高雄漢神店
    logger.info("=" * 50)
    logger.info("測試高雄漢神店")
    logger.info("=" * 50)

    kaohsiung_service = InlineService(store_type="kaohsiung_hanshin")
    kaohsiung_results = kaohsiung_service.check_availability()

    logger.info(f"高雄漢神店找到 {len(kaohsiung_results)} 個可用時段")
    for result in kaohsiung_results[:5]:  # 只顯示前5個結果
        logger.info(f"日期：{result.get('date')} - 時間：{result.get('times')} - {result.get('additional_info')}")

    # 測試所有店鋪
    logger.info("=" * 50)
    logger.info("測試所有店鋪")
    logger.info("=" * 50)

    all_service = InlineService(store_type="all")
    all_results = all_service.check_availability()

    logger.info(f"所有店鋪總共找到 {len(all_results)} 個可用時段")

    return len(all_results) > 0

if __name__ == "__main__":
    try:
        success = test_inline_service()
        if success:
            logger.success("測試完成，發現可用時段")
        else:
            logger.warning("測試完成，但沒有發現可用時段")
    except Exception as e:
        logger.error(f"測試失敗：{e}")
        sys.exit(1)