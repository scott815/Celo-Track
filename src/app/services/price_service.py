import requests
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class PriceService:
    BASE_URL = "https://api.coingecko.com/api/v3"

    def __init__(self):
        self._coin_list_cache = None
        self._coin_map = None

    def _get_coin_list(self):
        """Fetches the list of all coins from CoinGecko and caches it."""
        if self._coin_list_cache is None:
            try:
                response = requests.get(f"{self.BASE_URL}/coins/list")
                response.raise_for_status()
                self._coin_list_cache = response.json()
            except requests.RequestException as e:
                logger.error(f"Could not fetch coin list from CoinGecko: {e}")
                return None
        return self._coin_list_cache

    def _get_coin_id(self, coin_name):
        """Finds the CoinGecko ID for a given coin name or symbol."""
        if self._coin_map is None:
            coin_list = self._get_coin_list()
            if not coin_list:
                return None
            # Create a map for quick lookups: { "bitcoin": "bitcoin", "btc": "bitcoin", ... }
            self._coin_map = {coin['symbol'].lower(): coin['id'] for coin in coin_list}
            self._coin_map.update({coin['name'].lower(): coin['id'] for coin in coin_list})

        return self._coin_map.get(coin_name.lower())

    def get_historical_price(self, coin_name: str, date: datetime) -> float | None:
        """
        Fetches the historical price of a coin for a specific date.

        Args:
            coin_name: The name or symbol of the coin (e.g., "Bitcoin", "BTC").
            date: The date to fetch the price for.

        Returns:
            The price in USD, or None if not found.
        """
        coin_id = self._get_coin_id(coin_name)
        if not coin_id:
            logger.warning(f"Could not find a matching ID for coin '{coin_name}'")
            return None

        # CoinGecko API requires date in 'dd-mm-yyyy' format
        date_str = date.strftime('%d-%m-%Y')

        try:
            url = f"{self.BASE_URL}/coins/{coin_id}/history?date={date_str}"
            response = requests.get(url)
            response.raise_for_status()
            data = response.json()

            price = data.get("market_data", {}).get("current_price", {}).get("usd")
            if price:
                logger.info(f"Price for {coin_name} on {date_str}: ${price}")
                return price
            else:
                logger.warning(f"No price data found for {coin_name} on {date_str}")
                return None
        except requests.RequestException as e:
            logger.error(f"Error fetching historical price for {coin_name}: {e}")
            return None
