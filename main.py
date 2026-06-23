"""
訂位機器人主程序
"""
import argparse
import sys
from typing import List, Dict, Any
from loguru import logger

from config import settings
from services.feastogether_service import FeastogetherService
from services.eztable_service import EzTableService
from services.taiping_mountain_service import TaipingMountainService
from services.inline_service import InlineService
from utils.logger import setup_logger


class ReservationBot:
    """訂位機器人類"""
    
    def __init__(self):
        """初始化訂位機器人"""
        self.services = {
            'feastogether': FeastogetherService,
            'eztable': EzTableService,
            'taiping_mountain': TaipingMountainService,
            'inline': InlineService
        }
        self.logger = logger.bind(component="ReservationBot")
    
    def check_all_services(self, send_notification: bool = True) -> Dict[str, List[Dict[str, Any]]]:
        """
        檢查所有服務的可用性
        
        Args:
            send_notification: 是否發送通知
            
        Returns:
            Dict[str, List[Dict[str, Any]]]: 各服務的可用性結果
        """
        results = {}
        
        for service_name, service_class in self.services.items():
            try:
                self.logger.info(f"開始檢查 {service_name} 服務")
                
                # 所有服務都使用相同的初始化方式
                service = service_class()
                result = service.process_availability(send_notification)
                results[service_name] = result
                    
            except Exception as e:
                self.logger.error(f"檢查 {service_name} 服務時發生錯誤：{e}")
                results[service_name] = []
        
        return results
    
    def check_specific_service(self, service_name: str, **kwargs) -> List[Dict[str, Any]]:
        """
        檢查特定服務的可用性
        
        Args:
            service_name: 服務名稱
            **kwargs: 服務特定的參數
            
        Returns:
            List[Dict[str, Any]]: 可用性結果
        """
        if service_name not in self.services:
            self.logger.error(f"不支持的服務：{service_name}")
            return []
        
        try:
            self.logger.info(f"開始檢查 {service_name} 服務")
            service_class = self.services[service_name]
            service = service_class(**kwargs)
            return service.process_availability()
            
        except Exception as e:
            self.logger.error(f"檢查 {service_name} 服務時發生錯誤：{e}")
            return []
    
    def print_results(self, results: Dict[str, List[Dict[str, Any]]]) -> None:
        """
        打印結果摘要
        
        Args:
            results: 檢查結果
        """
        self.logger.info("=" * 50)
        self.logger.info("檢查結果摘要")
        self.logger.info("=" * 50)
        
        total_available = 0
        for service_name, availability_data in results.items():
            count = len(availability_data)
            total_available += count
            status = "有可用時段" if count > 0 else "無可用時段"
            self.logger.info(f"{service_name}: {status} ({count} 個時段)")
        
        self.logger.info(f"總計：{total_available} 個可用時段")
        self.logger.info("=" * 50)


def main():
    """主函數"""
    # 設置日誌
    setup_logger()
    
    # 解析命令行參數
    parser = argparse.ArgumentParser(description="訂位機器人")
    parser.add_argument(
        '--service',
        choices=['feastogether', 'eztable', 'taiping_mountain', 'inline', 'all'],
        default='all',
        help='要檢查的服務 (默認: all)'
    )
    parser.add_argument(
        '--restaurant',
        help='餐廳名稱 (僅適用於饗饗服務)'
    )
    parser.add_argument(
        '--store',
        choices=['taipei_hanlai', 'kaohsiung_hanshin', 'all'],
        default='all',
        help='店鋪選擇 (僅適用於 inline 服務)'
    )
    parser.add_argument(
        '--no-notification',
        action='store_true',
        help='不發送 Discord 通知'
    )
    parser.add_argument(
        '--config',
        help='配置文件路徑'
    )
    
    args = parser.parse_args()
    
    # 創建訂位機器人實例
    bot = ReservationBot()
    
    try:
        if args.service == 'all':
            # 檢查所有服務
            results = bot.check_all_services(not args.no_notification)
            bot.print_results(results)
        else:
            # 檢查特定服務
            kwargs = {}
            if args.service == 'feastogether' and args.restaurant:
                kwargs['restaurant_name'] = args.restaurant
            elif args.service == 'inline' and args.store:
                kwargs['store_type'] = args.store
            
            result = bot.check_specific_service(args.service, **kwargs)
            bot.print_results({args.service: result})
            
    except KeyboardInterrupt:
        logger.info("用戶中斷程序")
        sys.exit(0)
    except Exception as e:
        logger.error(f"程序執行時發生錯誤：{e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 