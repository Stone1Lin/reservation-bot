"""
基礎服務類
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
from loguru import logger
from utils.notifications import notification_service
from utils.helpers import transfer_date


class BaseReservationService(ABC):
    """訂位服務基礎類"""
    
    def __init__(self, service_name: str):
        """
        初始化服務
        
        Args:
            service_name: 服務名稱
        """
        self.service_name = service_name
        self.logger = logger.bind(service=service_name)
    
    @abstractmethod
    def check_availability(self) -> List[Dict[str, Any]]:
        """
        檢查可用性
        
        Returns:
            List[Dict[str, Any]]: 可用日期和時間的列表
        """
        pass
    
    @abstractmethod
    def make_reservation(self, date: str, time: str, **kwargs) -> bool:
        """
        進行訂位
        
        Args:
            date: 日期
            time: 時間
            **kwargs: 其他參數
            
        Returns:
            bool: 訂位是否成功
        """
        pass
    
    def process_availability(self, send_notification: bool = True) -> List[Dict[str, Any]]:
        """
        處理可用性檢查並發送通知
        
        Args:
            send_notification: 是否發送通知
            
        Returns:
            List[Dict[str, Any]]: 可用日期和時間的列表
        """
        try:
            self.logger.info("開始檢查可用性")
            availability_data = self.check_availability()
            
            if not availability_data:
                self.logger.info("沒有找到可用的訂位")
                return []
            
            self.logger.info(f"找到 {len(availability_data)} 個可用時段")
            
            if send_notification:
                self._send_availability_notifications(availability_data)
            
            return availability_data
            
        except Exception as e:
            self.logger.error(f"處理可用性檢查時發生錯誤：{e}")
            return []
    
    def _send_availability_notifications(self, availability_data) -> None:
        """
        發送可用性通知

        Args:
            availability_data: 可用性數據，可能是 List[Dict] 或 Dict[str, List[Dict]]
        """
        try:
            # 按房型組織數據並發送通知
            if isinstance(availability_data, dict):
                # 如果是字典格式（按房型分組）
                for room_type, room_data in availability_data.items():
                    if room_data:  # 確保有數據才發送
                        self._send_room_type_notification(room_type, room_data)
            elif isinstance(availability_data, list):
                # 如果是列表格式，直接處理
                if availability_data:
                    self._send_room_type_notification("", availability_data)
            else:
                self.logger.warning(f"不支持的 availability_data 格式：{type(availability_data)}")

        except Exception as e:
            self.logger.error(f"發送通知時發生錯誤：{e}")

    def _send_room_type_notification(self, room_type: str, room_data: List[Dict[str, Any]]) -> None:
        """
        發送單個房型的通知

        Args:
            room_type: 房型名稱
            room_data: 該房型的可用日期數據
        """
        try:
            if not room_data:
                return

            # 按月分組日期
            dates_by_month = {}
            current_year = datetime.now().year

            for data in room_data:
                if not isinstance(data, dict):
                    continue

                date_str = data.get('date', '').strip()
                if not date_str:
                    continue

                # 解析日期並獲取星期幾
                weekday = transfer_date(date_str)
                if not weekday:
                    continue

                # 嘗試解析日期獲取月份和日期
                try:
                    parsed_result = self._parse_date_string(date_str, current_year)
                    if parsed_result:
                        month_key, formatted_date = parsed_result
                        # 使用解析出的日期重新計算星期幾（確保準確性）
                        try:
                            # 從 month_key 和 formatted_date 重構完整日期
                            year, month = map(int, month_key.split('-'))
                            day = int(formatted_date.split(' ')[0])
                            full_date = datetime(year, month, day)
                            weekday_num = full_date.weekday()
                            weekday_chinese = ["一", "二", "三", "四", "五", "六", "日"][weekday_num]
                            formatted_date = f"{day:02d} (週{weekday_chinese})"
                        except (ValueError, IndexError):
                            # 如果重新計算失敗，使用原來的 weekday
                            formatted_date = f"{formatted_date.split(' ')[0]} (週{weekday})"
                    else:
                        self.logger.warning(f"無法解析日期格式：{date_str}")
                        continue

                    # 添加到對應月份
                    if month_key not in dates_by_month:
                        dates_by_month[month_key] = []
                    dates_by_month[month_key].append(formatted_date)

                except Exception as e:
                    self.logger.warning(f"解析日期 '{date_str}' 時發生錯誤：{e}")
                    continue

            if not dates_by_month:
                self.logger.warning(f"房型 '{room_type}' 沒有有效的日期數據")
                return

            # 構建通知消息
            message = f"🍽️ {self.service_name} 有可用訂位！\n📅 日期：\n"

            # 按月份排序並添加到消息中
            for month_key in sorted(dates_by_month.keys()):
                dates = sorted(list(set(dates_by_month[month_key])))  # 去重並排序
                dates_str = ", ".join(dates)
                message += f" - {month_key}:[{dates_str}]\n"

            message += "⏰ 時間：可預訂\n"

            if room_type:
                message += f"📝 備註：房型：{room_type}"

            # 發送通知
            notification_service.send_discord_notification(message)
            self.logger.info(f"已發送房型 '{room_type}' 的可用性通知")

        except Exception as e:
            self.logger.error(f"發送房型 '{room_type}' 通知時發生錯誤：{e}")

    def _parse_date_string(self, date_str: str, current_year: int) -> tuple:
        """
        解析日期字符串

        Args:
            date_str: 日期字符串
            current_year: 當前年份

        Returns:
            tuple: (month_key, formatted_date) 或 None
        """
        if not date_str:
            return None

        date_str = date_str.strip()
        current_month = datetime.now().month

        # 支援的日期格式
        date_formats = [
            ("%Y-%m-%d", lambda d: (f"{d.year}-{d.month:02d}", f"{d.day:02d}")),
            ("%Y/%m/%d", lambda d: (f"{d.year}-{d.month:02d}", f"{d.day:02d}")),
            ("%m-%d", lambda d: (f"{current_year}-{d.month:02d}", f"{d.day:02d}")),
            ("%m/%d", lambda d: (f"{current_year}-{d.month:02d}", f"{d.day:02d}")),
            ("%d", lambda d: (f"{current_year}-{current_month:02d}", f"{d.day:02d}")),
        ]

        # 如果是純數字，先嘗試作為日期處理
        if date_str.isdigit():
            try:
                day = int(date_str)
                if 1 <= day <= 31:
                    return (f"{current_year}-{current_month:02d}", f"{day:02d}")
            except ValueError:
                pass

        # 嘗試各種日期格式
        for date_format, formatter in date_formats:
            try:
                parsed_date = datetime.strptime(date_str, date_format)
                return formatter(parsed_date)
            except ValueError:
                continue

        # 嘗試提取數字模式
        import re
        patterns = [
            (r'(\d{4})[-/](\d{1,2})[-/](\d{1,2})', lambda m: (f"{m.group(1)}-{int(m.group(2)):02d}", f"{int(m.group(3)):02d}")),
            (r'(\d{1,2})[-/](\d{1,2})', lambda m: (f"{current_year}-{int(m.group(1)):02d}", f"{int(m.group(2)):02d}")),
            (r'(\d{1,2})', lambda m: (f"{current_year}-{current_month:02d}", f"{int(m.group(1)):02d}")),
        ]

        for pattern, formatter in patterns:
            match = re.search(pattern, date_str)
            if match:
                try:
                    return formatter(match)
                except (ValueError, IndexError):
                    continue

        self.logger.debug(f"無法解析日期字符串：{date_str}")
        return None

    def _log_availability(self, availability_data: List[Dict[str, Any]]) -> None:
        """
        記錄可用性信息
        
        Args:
            availability_data: 可用性數據
        """
        for data in availability_data:
            date = data.get('date', '')
            times = data.get('times', [])
            additional_info = data.get('additional_info', '')
            
            if date and times:
                weekday = transfer_date(date)
                times_str = ', '.join(times) if isinstance(times, list) else str(times)
                self.logger.info(f"可訂位日期：{date} ({weekday}) -> 可訂位時間：{times_str} {additional_info}") 