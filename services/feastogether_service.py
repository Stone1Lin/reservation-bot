"""
饗饗訂位服務
"""
import requests
import json
from typing import List, Dict, Any, Optional
from services.base_service import BaseReservationService
from config import settings, RESTAURANT_CONFIGS, DINING_PERIODS
from utils.helpers import transfer_date


class FeastogetherService(BaseReservationService):
    """饗賓訂位服務類"""
    
    def __init__(self, restaurant_name: Optional[str] = None):
        """
        初始化饗賓服務
        
        Args:
            restaurant_name: 餐廳名稱，如果為 None 則使用配置中的餐廳
        """
        self.restaurant_name = restaurant_name or settings.feastogether_restaurant
        super().__init__(f"饗賓-{self.restaurant_name}")
        self.store_id = RESTAURANT_CONFIGS.get(self.restaurant_name, {}).get('store_id', settings.feastogether_store_id)
        self.base_url = "https://www.feastogether.com.tw/api"
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Mobile Safari/537.36'
        })
    
    def check_availability(self) -> List[Dict[str, Any]]:
        """
        檢查可用性
        
        Returns:
            List[Dict[str, Any]]: 可用日期和時間的列表
        """
        availability_data = []
        
        # 只檢查配置中指定的用餐時段
        for period_name in settings.feastogether_dining_periods:
            if period_name not in DINING_PERIODS:
                self.logger.warning(f"未知的用餐時段：{period_name}")
                continue
                
            period_code = DINING_PERIODS[period_name]
            try:
                self.logger.info(f"檢查 {period_name} 時段")
                available_dates = self._get_available_dates(period_code)
                
                if not available_dates:
                    self.logger.info(f"{period_name} 時段無可用日期")
                    continue
                
                for date in available_dates:
                    available_times = self._get_available_times(period_code, date)
                    if available_times:
                        availability_data.append({
                            'date': date,
                            'times': available_times,
                            'period': period_name,
                            'additional_info': f"時段：{period_name}"
                        })
                        
            except Exception as e:
                self.logger.error(f"檢查 {period_name} 時段時發生錯誤：{e}")
        
        return availability_data
    
    def _get_available_dates(self, dining_type: str) -> List[str]:
        """
        獲取可用日期
        
        Args:
            dining_type: 用餐時段代碼
            
        Returns:
            List[str]: 可用日期列表
        """
        url = f"{self.base_url}/booking/getStoreBookingSituation"
        payload = {
            "storeId": self.store_id,
            "mealPeriod": dining_type,
            "peopleCount": settings.people_count
        }
        
        try:
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            
            if data.get('statusCode') == 1000:
                available_dates = []
                for situation in data.get('result', {}).get('situation', []):
                    if not situation.get('isFull', True):
                        available_dates.append(situation.get('date'))
                return available_dates
            else:
                self.logger.warning(f"獲取可用日期失敗：{data.get('message', '未知錯誤')}")
                return []
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"請求可用日期時發生錯誤：{e}")
            return []
    
    def _get_available_times(self, dining_type: str, date: str) -> List[str]:
        """
        獲取指定日期的可用時間
        
        Args:
            dining_type: 用餐時段代碼
            date: 日期
            
        Returns:
            List[str]: 可用時間列表
        """
        url = f"{self.base_url}/booking/searchBookingAble"
        payload = {
            "storeId": self.store_id,
            "adult": settings.people_count,
            "child": 0,
            "mealPeriod": dining_type,
            "mealDate": date
        }
        
        try:
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            
            if data.get('statusCode') == 1000:
                available_times = []
                for time_slot in data.get('result', {}).get('targetTimes', []):
                    if time_slot.get('isEnable', False):
                        available_times.append(time_slot.get('time'))
                return available_times
            else:
                self.logger.warning(f"獲取可用時間失敗：{data.get('message', '未知錯誤')}")
                return []
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"請求可用時間時發生錯誤：{e}")
            return []
    
    def make_reservation(self, date: str, time: str, **kwargs) -> bool:
        """
        進行訂位（需要登入功能）
        
        Args:
            date: 日期
            time: 時間
            **kwargs: 其他參數
            
        Returns:
            bool: 訂位是否成功
        """
        # TODO: 實現訂位功能，需要先登入
        self.logger.warning("訂位功能尚未實現")
        return False
    
    def login(self) -> bool:
        """
        登入饗饗系統
        
        Returns:
            bool: 登入是否成功
        """
        if not settings.feastogether_phone or not settings.feastogether_password:
            self.logger.error("未設置饗饗登入憑證")
            return False
        
        url = f"{self.base_url}/994f5388-d001-4ca4-a7b1-72750d4211cf/custSignIn"
        payload = {
            "act": settings.feastogether_phone,
            "pwd": settings.feastogether_password,
            "iCode": "+886",
            "countryCode": "TW",
            "memberAccessToken": ""
        }
        
        try:
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            
            if data.get('statusCode') == 1000:
                token = data.get('result', {}).get('customerLoginResp', {}).get('token')
                if token:
                    self.session.headers.update({'Authorization': f'Bearer {token}'})
                    self.logger.info("饗饗登入成功")
                    return True
            
            self.logger.error(f"饗饗登入失敗：{data.get('message', '未知錯誤')}")
            return False
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"登入時發生錯誤：{e}")
            return False 