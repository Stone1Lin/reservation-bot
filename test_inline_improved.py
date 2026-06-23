#!/usr/bin/env python3
"""
測試改進版的 Inline 服務
"""
import sys
import os

# 添加項目根目錄到 Python 路徑
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.inline_service_improved import InlineServiceImproved
from utils.logger import setup_logger
from loguru import logger


def test_inline_service():
    """測試 Inline 服務"""
    # 設置日誌
    setup_logger()

    logger.info("=" * 60)
    logger.info("測試改進版 Inline 服務")
    logger.info("=" * 60)

    try:
        # 創建服務實例
        service = InlineServiceImproved(store_type='taipei_hanlai')

        logger.info("開始檢查可用性...")

        # 檢查可用性（不發送通知）
        availability = service.check_availability()

        logger.info("=" * 60)
        logger.info("測試結果")
        logger.info("=" * 60)

        if availability:
            logger.info(f"✓ 成功找到 {len(availability)} 個可用時段")
            for item in availability:
                logger.info(f"  - 日期：{item['date']}")
                logger.info(f"    時段：{', '.join(item['times'])}")
                logger.info(f"    店鋪：{item['store']}")
                logger.info("")
        else:
            logger.warning("✗ 未找到可用時段或訪問失敗")

        return True

    except Exception as e:
        logger.error(f"測試失敗：{e}")
        import traceback
        logger.error(traceback.format_exc())
        return False


def test_comparison():
    """比較原版和改進版的效果"""
    from services.inline_service import InlineService

    logger.info("=" * 60)
    logger.info("比較測試：原版 vs 改進版")
    logger.info("=" * 60)

    # 測試原版
    logger.info("\n[1/2] 測試原版服務...")
    try:
        original_service = InlineService(store_type='taipei_hanlai')
        original_result = original_service.check_availability()
        logger.info(f"原版結果：{'成功' if original_result else '失敗'}")
    except Exception as e:
        logger.error(f"原版測試失敗：{e}")
        original_result = []

    # 測試改進版
    logger.info("\n[2/2] 測試改進版服務...")
    try:
        improved_service = InlineServiceImproved(store_type='taipei_hanlai')
        improved_result = improved_service.check_availability()
        logger.info(f"改進版結果：{'成功' if improved_result else '失敗'}")
    except Exception as e:
        logger.error(f"改進版測試失敗：{e}")
        improved_result = []

    # 比較結果
    logger.info("\n" + "=" * 60)
    logger.info("比較結果")
    logger.info("=" * 60)
    logger.info(f"原版找到時段數：{len(original_result)}")
    logger.info(f"改進版找到時段數：{len(improved_result)}")

    if len(improved_result) > len(original_result):
        logger.info("✓ 改進版表現更好")
    elif len(improved_result) == len(original_result) == 0:
        logger.warning("兩者都失敗了，可能需要進一步調整")
    else:
        logger.info("結果相同")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="測試改進版 Inline 服務")
    parser.add_argument(
        '--compare',
        action='store_true',
        help='比較原版和改進版的效果'
    )
    parser.add_argument(
        '--store',
        choices=['taipei_hanlai', 'kaohsiung_hanshin'],
        default='taipei_hanlai',
        help='選擇測試的店鋪'
    )

    args = parser.parse_args()

    if args.compare:
        test_comparison()
    else:
        test_inline_service()
