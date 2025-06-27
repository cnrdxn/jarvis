import requests
import json
import os
from classes.Config import Config

class News:
    def __init__(self) -> None:
        self.api_key = Config().get_key("API_KEYS", "newsapi")
        self.base_url = "https://newsapi.org/v2/top-headlines"
        self.whitelist_path = "artifacts/news_whitelist.txt"
        self.blacklist_path = "artifacts/news_blacklist.txt"
        self.max_stories = 3
    
    def _load_word_list(self, file_path):
        """Load words from a file, one per line"""
        try:
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    return [line.strip().lower() for line in f if line.strip()]
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
        return []
    
    def _filter_articles_by_blacklist(self, articles):
        """Filter articles against the blacklist"""
        if not articles:
            return []
        
        blacklist_words = self._load_word_list(self.blacklist_path)
        if not blacklist_words:
            return articles
        
        filtered_articles = []
        for article in articles:
            title = (article.get('title') or '').lower()
            description = (article.get('description') or '').lower()
            
            # Check if article title or description contains blacklisted words
            contains_blacklisted = any(
                blacklist_word in title or blacklist_word in description 
                for blacklist_word in blacklist_words
            )
            
            if not contains_blacklisted:
                filtered_articles.append(article)
        
        return filtered_articles
    
    def _get_fallback_articles(self, original_keyword, needed_count, country="us"):
        """Get fallback articles using whitelist keywords and blacklist filtering"""
        all_articles = []
        fallback_keywords = []
        
        # Try whitelist keywords
        whitelist_words = self._load_word_list(self.whitelist_path)
        blacklist_words = self._load_word_list(self.blacklist_path)
        
        for keyword in whitelist_words:
            if len(all_articles) >= needed_count:
                break
                
            try:
                params = {
                    'apiKey': self.api_key,
                    'country': country,
                    'q': keyword,
                    'pageSize': needed_count
                }
                
                response = requests.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()
                
                if data.get('status') == 'ok' and data.get('articles'):
                    for article in data.get('articles', []):
                        if len(all_articles) >= needed_count:
                            break
                        
                        title = article.get('title', '').lower()
                        url = article.get('url', '')
                        # Check if article title contains blacklisted words and avoid duplicates
                        if not any(blacklist_word in title for blacklist_word in blacklist_words):
                            # Avoid duplicates by checking URL
                            if not any(existing['url'] == url for existing in all_articles):
                                all_articles.append(article)
                                if keyword not in fallback_keywords:
                                    fallback_keywords.append(keyword)
                            
            except Exception as e:
                continue
        
        # If still need more, get general headlines and filter by blacklist
        if len(all_articles) < needed_count:
            try:
                params = {
                    'apiKey': self.api_key,
                    'country': country,
                    'pageSize': needed_count * 2  # Get extra to account for filtering
                }
                
                response = requests.get(self.base_url, params=params)
                response.raise_for_status()
                data = response.json()
                
                if data.get('status') == 'ok' and data.get('articles'):
                    for article in data.get('articles', []):
                        if len(all_articles) >= needed_count:
                            break
                        
                        title = article.get('title', '').lower()
                        # Check if article title contains blacklisted words
                        if not any(blacklist_word in title for blacklist_word in blacklist_words):
                            # Avoid duplicates
                            if not any(existing['url'] == article.get('url') for existing in all_articles):
                                all_articles.append(article)
                                
            except Exception as e:
                pass
        
        return all_articles[:needed_count], fallback_keywords
        
    def get_news_headlines_voice(self, keyword="", num_stories=None, country="us"):
        """
        Get news headlines formatted for voice reading (just headlines)
        Args:
            keyword: Search term for filtering news (optional)
            num_stories: Number of stories to return (default: self.max_stories)
            country: Country code for news (default 'us')
        """
        # Use max_stories if num_stories not specified
        if num_stories is None:
            num_stories = self.max_stories
            
        try:
            params = {
                'apiKey': self.api_key,
                'country': country,
                'pageSize': min(num_stories * 2, 20)  # Get extra to account for blacklist filtering
            }
            
            original_keyword = keyword
            original_articles = []
            
            # Add keyword search if provided
            if keyword and keyword.strip():
                params['q'] = keyword.strip()
            
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('status') != 'ok':
                return {
                    'success': False,
                    'error': f"News API error: {data.get('message', 'Unknown error')}"
                }
            
            original_articles = data.get('articles', [])
            
            # Apply blacklist filtering to original articles
            original_articles = self._filter_articles_by_blacklist(original_articles)
            
            # Check if we need fallback articles
            need_fallback = False
            fallback_message = ""
            if original_keyword and original_keyword.strip():
                if len(original_articles) < num_stories and len(original_articles) > 0:
                    # Found some articles but not enough
                    need_fallback = True
                    fallback_message = f"I only found {len(original_articles)} story about '{original_keyword}', so I found these as well: "
                elif len(original_articles) == 0:
                    # Found no articles for the keyword
                    need_fallback = True
                    fallback_message = f"I couldn't find any stories about '{original_keyword}', so here are some other interesting headlines: "
            
            if need_fallback:
                needed_count = num_stories - len(original_articles)
                fallback_articles, fallback_keywords = self._get_fallback_articles(original_keyword, needed_count, country)
                all_articles = original_articles + fallback_articles
            else:
                all_articles = original_articles
                
            if not all_articles:
                search_term = f" about '{original_keyword}'" if original_keyword else ""
                return {
                    'success': False,
                    'error': f"No news articles found{search_term}"
                }
            
            # Format headlines for voice reading (as prompt for AI)
            headlines_text = ""
            fallback_info = ""
            
            if need_fallback and fallback_message:
                fallback_info = f"FALLBACK NOTE: {fallback_message}\n\n"
            
            for article in all_articles[:num_stories]:
                title = article.get('title', 'No title available')
                description = article.get('description', '')
                
                # Clean up title (remove source attribution if present)
                if ' - ' in title:
                    title = title.split(' - ')[0]
                # Remove any URLs that might be in the title
                import re
                title = re.sub(r'http[s]?://\S+', '', title).strip()
                
                # Add brief description if available and helpful
                if description and len(description) < 200:
                    headlines_text += f"- {title} - {description}\n"
                else:
                    headlines_text += f"- {title}\n"
            
            # Build the prompt for AI to speak naturally
            prompt_location = "prompts/news_voice_prompt.txt"
            try:
                with open(prompt_location, 'r') as f:
                    news_prompt = f.read()
            except FileNotFoundError:
                # Fallback if prompt file doesn't exist
                news_prompt = "Here are the news headlines. Please speak about them naturally, not as a numbered list:"
            
            final_prompt = news_prompt + "\n\n" + fallback_info + headlines_text
            
            return final_prompt
            
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f"Network error: {str(e)}"
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Unexpected error: {str(e)}"
            }
    
    def get_news_headlines_display(self, keyword="", num_stories=None, country="us"):
        """
        Get news headlines with links formatted for display
        Args:
            keyword: Search term for filtering news (optional)
            num_stories: Number of stories to return (default: self.max_stories)
            country: Country code for news (default 'us')
        """
        # Use max_stories if num_stories not specified
        if num_stories is None:
            num_stories = self.max_stories
            
        try:
            params = {
                'apiKey': self.api_key,
                'country': country,
                'pageSize': min(num_stories * 2, 20)  # Get extra to account for blacklist filtering
            }
            
            original_keyword = keyword
            original_articles = []
            
            # Add keyword search if provided
            if keyword and keyword.strip():
                params['q'] = keyword.strip()
            
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('status') != 'ok':
                return {
                    'success': False,
                    'error': f"News API error: {data.get('message', 'Unknown error')}"
                }
            
            original_articles = data.get('articles', [])
            
            # Apply blacklist filtering to original articles
            original_articles = self._filter_articles_by_blacklist(original_articles)
            
            # Check if we need fallback articles
            need_fallback = False
            fallback_message = ""
            if original_keyword and original_keyword.strip():
                if len(original_articles) < num_stories and len(original_articles) > 0:
                    # Found some articles but not enough
                    need_fallback = True
                    fallback_message = f"I only found {len(original_articles)} story about '{original_keyword}', so I found these as well: "
                elif len(original_articles) == 0:
                    # Found no articles for the keyword
                    need_fallback = True
                    fallback_message = f"I couldn't find any stories about '{original_keyword}', so here are some other interesting headlines: "
            
            if need_fallback:
                needed_count = num_stories - len(original_articles)
                fallback_articles, fallback_keywords = self._get_fallback_articles(original_keyword, needed_count, country)
                all_articles = original_articles + fallback_articles
            else:
                all_articles = original_articles
                
            if not all_articles:
                search_term = f" about '{original_keyword}'" if original_keyword else ""
                return {
                    'success': False,
                    'error': f"No news articles found{search_term}"
                }
            
            # Format headlines with links for display
            news_items = []
            for i, article in enumerate(all_articles[:num_stories], 1):
                title = article.get('title', 'No title available')
                url = article.get('url', 'No URL available')
                source = article.get('source', {}).get('name', 'Unknown source')
                description = article.get('description', '')
                
                # Clean up title (remove source attribution if present)
                if ' - ' in title:
                    title = title.split(' - ')[0]
                
                news_items.append({
                    'number': i,
                    'title': title,
                    'url': url,
                    'source': source,
                    'description': description
                })
            
            result = {
                'success': True,
                'articles': news_items,
                'count': len(news_items),
                'keyword': original_keyword if original_keyword else None
            }
            
            # Add fallback message if we used fallback articles
            if need_fallback and fallback_message:
                result['fallback_message'] = fallback_message
            
            return result
            
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f"Network error: {str(e)}"
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Unexpected error: {str(e)}"
            }

    def execute(self, payload):
        """
        Standardized entry point for all NewsSkill actions
        Expected payload format:
        {
            "skill": "NewsSkill",
            "action": "get_news_headlines_voice" or "get_news_headlines_display",
            "params": {
                "keyword": "tech" (optional),
                "num_stories": 5 (optional, default 5),
                "country": "us" (optional, default "us")
            }
        }
        """
        try:
            action = payload.get("action")
            params = payload.get("params", {})
            
            # Validate action exists
            if not hasattr(self, action):
                return {
                    "success": False,
                    "error": f"Action '{action}' not supported",
                    "available_actions": ["get_news_headlines_voice", "get_news_headlines_display"]
                }
            
            # Execute the method
            method = getattr(self, action)
            
            # Extract parameters with defaults
            keyword = params.get("keyword", "")
            num_stories = params.get("num_stories", self.max_stories)
            country = params.get("country", "us")
            
            # Validate num_stories is reasonable
            if not isinstance(num_stories, int) or num_stories < 1 or num_stories > 20:
                num_stories = self.max_stories
            
            result = method(keyword=keyword, num_stories=num_stories, country=country)
            
            # Handle different return types
            if action == "get_news_headlines_voice":
                # Voice method returns a string prompt or error dict
                if isinstance(result, str):
                    return {
                        "success": True,
                        "action": action,
                        "result": result
                    }
                else:
                    # Error case - result is a dict with error info
                    return {
                        "success": False,
                        "error": result.get('error', 'Unknown error occurred')
                    }
            else:
                # Display method returns a dict
                if result.get('success'):
                    return {
                        "success": True,
                        "action": action,
                        "result": result
                    }
                else:
                    return {
                        "success": False,
                        "error": result.get('error', 'Unknown error occurred')
                    }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }