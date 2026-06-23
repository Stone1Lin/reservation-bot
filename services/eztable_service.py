"""
ezTable 訂位服務
"""
import requests
from datetime import datetime, timedelta
from urllib.parse import urlencode
from typing import List, Dict, Any
from services.base_service import BaseReservationService
from config import settings
from utils.helpers import transfer_date
from utils.notifications import notification_service


class EzTableService(BaseReservationService):
    """ezTable 訂位服務類"""

    def __init__(self, restaurant_name: str = "ezTable"):
        """
        初始化 ezTable 服務

        Args:
            restaurant_name: 餐廳名稱
        """
        super().__init__(restaurant_name)
        self.restaurant_name = restaurant_name

        # 支援多個餐廳ID，從設定中讀取
        self.restaurant_ids = self._parse_restaurant_ids(settings.eztable_restaurant_id)
        self.people_count = settings.eztable_people_count
        self.base_url = "https://api-evo.eztable.com"
        self.session = requests.Session()

        self.logger.info(f"初始化 ezTable 服務，餐廳IDs: {self.restaurant_ids}, 人數: {self.people_count}")

    def _parse_restaurant_ids(self, restaurant_id_str: str) -> List[str]:
        """
        解析餐廳ID字串，支援多個ID用逗號分隔

        Args:
            restaurant_id_str: 餐廳ID字串，如 "17565,17768"

        Returns:
            List[str]: 餐廳ID列表
        """
        if not restaurant_id_str:
            return []

        # 移除空白並分割
        ids = [rid.strip() for rid in restaurant_id_str.split(',') if rid.strip()]
        return ids
    
    def check_availability(self, days_ahead: int = 90) -> Dict[str, List[Dict[str, Any]]]:
        """
        檢查可用性 - 掃描未來一段時間內所有可用日期

        Args:
            days_ahead: 檢查未來多少天的可用性（預設30天）

        Returns:
            Dict[str, List[Dict[str, Any]]]: 按餐廳分組的可用日期和時間
            格式：{
                "17565": [{"date": "2025-09-15", "weekday": "一", "times": ["18:00"], "restaurant_name": "台北店"}],
                "17768": [{"date": "2025-09-16", "weekday": "二", "times": ["19:00"], "restaurant_name": "高雄店"}]
            }
        """
        try:
            if not self.restaurant_ids:
                self.logger.warning("沒有配置餐廳ID")
                return {}

            # 餐廳ID對應名稱
            restaurant_names = {
                "17565": "台北店",
                "17768": "高雄店"
            }

            self.logger.info(f"檢查 {len(self.restaurant_ids)} 個餐廳未來 {days_ahead} 天的所有可訂位日期")

            all_availability = {}

            # 生成未來日期範圍
            today = datetime.now()
            dates_to_check = [(today + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(days_ahead)]

            self.logger.info(f"掃描日期範圍：{dates_to_check[0]} 到 {dates_to_check[-1]}")

            for date in dates_to_check:
                try:
                    date_availability = self._check_date_availability(date)
                    if date_availability:
                        # 將每個日期的結果合併到總結果中
                        for restaurant_id, slots in date_availability.items():
                            if restaurant_id not in all_availability:
                                all_availability[restaurant_id] = []

                            if slots:  # 如果該餐廳該日期有可用時段
                                weekday = transfer_date(date)
                                available_times = [slot['time'] for slot in slots if slot.get('available', False)]

                                if available_times:  # 只有真正可用的時段才加入
                                    restaurant_date_info = {
                                        'date': date,
                                        'weekday': weekday,
                                        'times': available_times,
                                        'slots': slots,  # 保留完整的時段信息
                                        'restaurant_name': restaurant_names.get(restaurant_id, f"餐廳{restaurant_id}"),
                                        'restaurant_id': restaurant_id,
                                        'additional_info': f"{restaurant_names.get(restaurant_id, f'餐廳{restaurant_id}')} - {len(available_times)}個時段"
                                    }
                                    all_availability[restaurant_id].append(restaurant_date_info)

                except Exception as e:
                    self.logger.error(f"檢查日期 {date} 可用性時發生錯誤：{e}")
                    continue

            # 統計結果並按餐廳分別顯示
            for restaurant_id, availability_list in all_availability.items():
                restaurant_name = restaurant_names.get(restaurant_id, f"餐廳{restaurant_id}")
                total_days = len(availability_list)
                total_slots = sum(len(item['times']) for item in availability_list)

                if total_days > 0:
                    self.logger.info(f"{restaurant_name} (ID: {restaurant_id}): {total_days} 個可訂位日期，共 {total_slots} 個時段")

                    # 顯示前5個可用日期作為範例
                    for i, item in enumerate(availability_list[:5]):
                        times_str = ", ".join(item['times'][:3])  # 只顯示前3個時間
                        if len(item['times']) > 3:
                            times_str += f" 等{len(item['times'])}個時段"
                        self.logger.info(f"  - {item['date']} (週{item['weekday']}): {times_str}")

                    if total_days > 5:
                        self.logger.info(f"  ... 還有 {total_days - 5} 個日期")
                else:
                    self.logger.info(f"{restaurant_name} (ID: {restaurant_id}): 未來 {days_ahead} 天內沒有可用時段")

            return all_availability

        except Exception as e:
            self.logger.error(f"檢查可用性時發生錯誤：{e}")
            return {}

    def _check_date_availability(self, date: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        檢查指定日期所有餐廳的可用性

        Args:
            date: 日期字符串，格式為 "YYYY-MM-DD"

        Returns:
            Dict[str, List[Dict[str, Any]]]: 餐廳ID對應的可用時段列表
        """
        try:
            # 構建API URL
            rids = ",".join(self.restaurant_ids)
            params = {
                'people': self.people_count,
                'date': date,
                'rids': rids
            }

            url = f"{self.base_url}/v3/restaurants/quotas?{urlencode(params)}"

            self.logger.debug(f"請求URL: {url}")

            response = self.session.get(url)
            response.raise_for_status()
            data = response.json()

            self.logger.debug(f"API回應 ({date}): {data}")

            # 處理回應數據
            result = {}
            for restaurant_id in self.restaurant_ids:
                slots = data.get(restaurant_id, [])
                result[restaurant_id] = slots

                if slots:
                    self.logger.info(f"餐廳 {restaurant_id} 在 {date} 有 {len(slots)} 個可用時段")
                else:
                    self.logger.debug(f"餐廳 {restaurant_id} 在 {date} 沒有可用時段")

            return result

        except requests.exceptions.RequestException as e:
            self.logger.error(f"檢查日期 {date} 可用性時發生網路錯誤：{e}")
            return {}
        except Exception as e:
            self.logger.error(f"檢查日期 {date} 可用性時發生錯誤：{e}")
            return {}
    
    def make_reservation(self, date: str, time: str, **kwargs) -> bool:
        """
        進行訂位（需要登入功能）

        Args:
            date: 日期
            time: 時間
            **kwargs: 其他參數，可包含 restaurant_id

        Returns:
            bool: 訂位是否成功
        """
        # TODO: 實現訂位功能，需要先登入
        restaurant_id = kwargs.get('restaurant_id', self.restaurant_ids[0] if self.restaurant_ids else None)
        self.logger.warning(f"訂位功能尚未實現 (restaurant_id={restaurant_id}, date={date}, time={time})")
        return False

    def get_all_available_dates(self, max_days: int = 60) -> Dict[str, List[Dict[str, Any]]]:
        """
        獲取所有可訂位日期（不限定在特定天數內）

        Args:
            max_days: 最大掃描天數（避免無限掃描）

        Returns:
            Dict[str, List[Dict[str, Any]]]: 所有可訂位日期
        """
        self.logger.info(f"開始掃描未來 {max_days} 天內的所有可訂位日期")
        return self.check_availability(days_ahead=max_days)

    def get_restaurant_info(self) -> Dict[str, Any]:
        """
        獲取餐廳信息

        Returns:
            Dict[str, Any]: 餐廳信息
        """
        restaurant_names = {
            "17565": "台北店",
            "17768": "高雄店",
            "17778": "桃園台茂店",
        }

        return {
            'service_name': self.service_name,
            'restaurant_ids': self.restaurant_ids,
            'restaurant_names': {rid: restaurant_names.get(rid, f"餐廳{rid}") for rid in self.restaurant_ids},
            'people_count': self.people_count,
            'base_url': self.base_url
        }

    def test_api_connection(self) -> bool:
        """
        測試API連接和回應格式

        Returns:
            bool: 連接是否成功
        """
        try:
            # 測試今天的可用性
            test_date = datetime.now().strftime('%Y-%m-%d')
            self.logger.info(f"測試API連接，檢查日期：{test_date}")

            result = self._check_date_availability(test_date)
            if result:
                self.logger.info("✅ API連接成功")
                for rid, slots in result.items():
                    restaurant_name = "台北店" if rid == "17565" else "高雄店" if rid == "17768" else f"桃園台茂店" if rid=="17778" else f"餐廳{rid}"
                    if slots:
                        self.logger.info(f"✅ {restaurant_name} (ID: {rid}): 找到 {len(slots)} 個時段")
                    else:
                        self.logger.info(f"ℹ️ {restaurant_name} (ID: {rid}): 今日無可用時段")
                return True
            else:
                self.logger.warning("❌ API回應為空")
                return False

        except Exception as e:
            self.logger.error(f"❌ API連接測試失敗：{e}")
            return False

    def _send_availability_notifications(self, availability_data: Dict[str, List[Dict[str, Any]]]) -> None:
        """
        發送 eztable 特定格式的可用性通知

        Args:
            availability_data: 按餐廳ID分組的可用性數據
        """
        try:
            if not isinstance(availability_data, dict):
                self.logger.warning(f"不支持的 availability_data 格式：{type(availability_data)}")
                return

            # 餐廳ID到名稱的映射
            restaurant_names = {
                "17565": "島語 - 台北漢來店",
                "17768": "島語 - 高雄店",
                "17778": "島語 - 桃園台茂店"
            }

            for restaurant_id, restaurant_data in availability_data.items():
                if restaurant_data:  # 確保有數據才發送
                    self._send_restaurant_notification(restaurant_id, restaurant_data, restaurant_names)

        except Exception as e:
            self.logger.error(f"發送通知時發生錯誤：{e}")

    def _send_restaurant_notification(self, restaurant_id: str, restaurant_data: List[Dict[str, Any]], restaurant_names: Dict[str, str]) -> None:
        """
        發送單個餐廳的通知

        Args:
            restaurant_id: 餐廳ID
            restaurant_data: 該餐廳的可用日期數據
            restaurant_names: 餐廳名稱映射
        """
        try:
            if not restaurant_data:
                return

            restaurant_name = restaurant_names.get(restaurant_id, f"餐廳{restaurant_id}")

            # 按月份分組日期
            dates_by_month = {}

            for date_info in restaurant_data:
                date_str = date_info.get('date', '')
                weekday = date_info.get('weekday', '')

                if not date_str or not weekday:
                    continue

                try:
                    # 解析日期獲取月份
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    month_key = f"{date_obj.year}-{date_obj.month:02d}"
                    formatted_date = f"{date_obj.day:02d} (週{weekday})"

                    if month_key not in dates_by_month:
                        dates_by_month[month_key] = []
                    dates_by_month[month_key].append(formatted_date)

                except Exception as e:
                    self.logger.warning(f"解析日期 '{date_str}' 時發生錯誤：{e}")
                    continue

            if not dates_by_month:
                self.logger.warning(f"餐廳 '{restaurant_id}' 沒有有效的日期數據")
                return

            # 構建通知消息
            message = f"🍽️ ezTable-{restaurant_name} 有可用訂位！\n📅 日期：\n"

            # 按月份排序並添加到消息中
            for month_key in sorted(dates_by_month.keys()):
                dates = sorted(list(set(dates_by_month[month_key])))  # 去重並排序
                dates_str = ", ".join(dates)
                message += f" - {month_key}:[{dates_str}]\n"

            message += "⏰ 時間：可預訂\n"
            message += f"📝 備註：{restaurant_name}"

            # 發送通知
            notification_service.send_discord_notification(message)
            self.logger.info(f"已發送餐廳 '{restaurant_name}' 的可用性通知")

        except Exception as e:
            self.logger.error(f"發送餐廳 '{restaurant_id}' 通知時發生錯誤：{e}") 