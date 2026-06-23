"""
通用輔助函數模組
"""
from datetime import datetime
from typing import List, Optional
from loguru import logger
import calendar


def _create_smart_datetime(year: int, month: int, day: int) -> Optional[datetime]:
    """
    智能創建日期時間對象，如果當前月份沒有指定日期，則嘗試下個月

    Args:
        year: 年份
        month: 月份
        day: 日期

    Returns:
        datetime: 創建的日期時間對象，失敗則返回 None
    """
    try:
        # 首先嘗試使用當前月份
        return datetime(year, month, day)
    except ValueError:
        try:
            # 如果當前月份沒有這個日期，嘗試下個月
            next_month = month + 1
            next_year = year
            if next_month > 12:
                next_month = 1
                next_year += 1

            # 檢查下個月是否有這個日期
            max_day = calendar.monthrange(next_year, next_month)[1]
            if day <= max_day:
                return datetime(next_year, next_month, day)
            else:
                # 如果下個月也沒有，使用下個月的最後一天
                return datetime(next_year, next_month, max_day)

        except ValueError:
            # 如果還是失敗，返回當前月份的最後一天
            try:
                max_day = calendar.monthrange(year, month)[1]
                return datetime(year, month, min(day, max_day))
            except ValueError:
                return None


def transfer_date(date: str) -> Optional[str]:
    """
    將日期字符串轉換為星期幾

    Args:
        date: 日期字符串，支援多種格式：
              - "YYYY-MM-DD" (完整日期)
              - "MM-DD" (月-日)
              - "DD" (日)
              - "YYYY/MM/DD" (斜線分隔)
              - "MM/DD" (月/日)

    Returns:
        str: 星期幾的中文表示，如果轉換失敗則返回 None
    """
    if not date or not isinstance(date, str):
        logger.warning(f"無效的日期輸入：{date}")
        return None

    date = date.strip()
    current_year = datetime.now().year
    current_month = datetime.now().month

    # 支援的日期格式列表
    date_formats = [
        "%Y-%m-%d",  # 2024-01-27
        "%Y/%m/%d",  # 2024/01/27
        "%m-%d",     # 01-27
        "%m/%d",     # 01/27
        "%d",        # 27
    ]

    input_datetime = None

    for date_format in date_formats:
        try:
            parsed_date = datetime.strptime(date, date_format)

            # 根據格式補充缺失的年份和月份
            if date_format == "%d":  # 只有日
                input_datetime = parsed_date.replace(year=current_year, month=current_month)
            elif date_format in ["%m-%d", "%m/%d"]:  # 只有月-日
                input_datetime = parsed_date.replace(year=current_year)
            else:  # 完整日期
                input_datetime = parsed_date

            break

        except ValueError:
            continue

    if input_datetime is None:
        # 嘗試解析其他可能的格式
        try:
            # 嘗試直接轉換為整數（表示日期）
            day = int(date)
            if 1 <= day <= 31:
                # 智能處理日期：如果當前月份沒有這麼多天，使用下個月
                input_datetime = _create_smart_datetime(current_year, current_month, day)
        except (ValueError, TypeError):
            pass

    if input_datetime is None:
        logger.error(f"無法解析日期格式：{date}")
        return None

    try:
        weekday = input_datetime.weekday()
        days_of_week = ["一", "二", "三", "四", "五", "六", "日"]
        return days_of_week[weekday]
    except Exception as e:
        logger.error(f"計算星期幾時發生錯誤：{date}，錯誤信息：{e}")
        return None


def format_time_list(times: List[str]) -> str:
    """
    格式化時間列表為字符串
    
    Args:
        times: 時間列表
        
    Returns:
        str: 格式化後的時間字符串
    """
    if not times:
        return "無"
    return ", ".join(times)


def validate_date_format(date: str) -> bool:
    """
    驗證日期格式是否正確
    
    Args:
        date: 日期字符串
        
    Returns:
        bool: 格式是否正確
    """
    try:
        datetime.strptime(date, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def safe_int(value: str, default: int = 0) -> int:
    """
    安全地將字符串轉換為整數
    
    Args:
        value: 要轉換的值
        default: 轉換失敗時的默認值
        
    Returns:
        int: 轉換後的整數
    """
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def truncate_string(text: str, max_length: int = 100) -> str:
    """
    截斷字符串到指定長度
    
    Args:
        text: 原始字符串
        max_length: 最大長度
        
    Returns:
        str: 截斷後的字符串
    """
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..." 