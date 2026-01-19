"""
模块说明：
本模块提供语录网站的 HTTP 服务，支持用户认证、上传语录/标签、评论等功能。
"""

import json
import os
import uuid
import urllib.parse
import socket
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler


# 配置常量
INVITE_CODE = "ganxiedxygeizhegewangzhanshengming"
SESSION_STORAGE = {}  # 简单的内存会话存储


def load_json_file(file_path, default_value):
    """
    加载 JSON 文件。
    输入：file_path（文件路径）、default_value（默认值）。
    输出：JSON 数据或默认值。
    作用：安全读取 JSON 文件，不存在时返回默认值。
    """
    try:
        if not os.path.exists(file_path):
            return default_value

        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception as error:
        print(f"读取 JSON 失败：{file_path} - {error}")
        return default_value


def save_json_file(file_path, data):
    """
    保存 JSON 文件。
    输入：file_path（文件路径）、data（数据）。
    输出：bool（成功/失败）。
    作用：安全写入 JSON 文件。
    """
    try:
        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        return True
    except Exception as error:
        print(f"保存 JSON 失败：{file_path} - {error}")
        return False


def parse_request_body(handler):
    """
    解析请求体 JSON。
    输入：handler（请求处理器）。
    输出：字典或 None。
    作用：从 POST 请求中提取 JSON 数据。
    """
    try:
        content_length = int(handler.headers.get("Content-Length", 0))
        if content_length == 0:
            return None

        body = handler.rfile.read(content_length)
        return json.loads(body.decode("utf-8"))
    except Exception as error:
        print(f"解析请求体失败：{error}")
        return None


def get_session_user(handler):
    """
    获取当前会话用户。
    输入：handler（请求处理器）。
    输出：用户名或 None。
    作用：从 Cookie 中提取登录用户。
    """
    try:
        cookies = handler.headers.get("Cookie", "")
        if not cookies:
            return None

        for cookie in cookies.split(";"):
            cookie = cookie.strip()
            if cookie.startswith("session="):
                session_id = cookie.split("=", 1)[1]
                return SESSION_STORAGE.get(session_id)

        return None
    except Exception as error:
        print(f"获取会话失败：{error}")
        return None


def create_session(username):
    """
    创建会话。
    输入：username（用户名）。
    输出：session_id（会话ID）。
    作用：为用户创建新的会话。
    """
    try:
        session_id = str(uuid.uuid4())
        SESSION_STORAGE[session_id] = username
        return session_id
    except Exception as error:
        print(f"创建会话失败：{error}")
        return None


def send_json_response(handler, data, status_code=200):
    """
    发送 JSON 响应。
    输入：handler、data、status_code。
    输出：无。
    作用：统一返回 JSON 格式响应。
    """
    try:
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        handler.send_response(status_code)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Content-Length", str(len(payload)))
        handler.send_header("Access-Control-Allow-Origin", "*")
        handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        handler.send_header("Access-Control-Allow-Headers", "Content-Type")
        handler.end_headers()
        handler.wfile.write(payload)
    except Exception as error:
        print(f"响应发送失败：{error}")


def send_cors_headers(handler):
    """
    发送 CORS 预检响应头。
    输入：handler（请求处理器）。
    输出：无。
    作用：处理 OPTIONS 请求。
    """
    try:
        handler.send_response(200)
        handler.send_header("Access-Control-Allow-Origin", "*")
        handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        handler.send_header("Access-Control-Allow-Headers", "Content-Type")
        handler.end_headers()
    except Exception as error:
        print(f"发送 CORS 头失败：{error}")


class QuotesRequestHandler(BaseHTTPRequestHandler):
    """
    请求处理器：处理所有 API 和静态文件请求。
    """

    def do_OPTIONS(self):
        """
        处理 OPTIONS 预检请求。
        输入：无。
        输出：无。
        作用：支持 CORS 跨域。
        """
        try:
            send_cors_headers(self)
        except Exception as error:
            print(f"OPTIONS 处理失败：{error}")

    def do_GET(self):
        """
        处理 GET 请求。
        输入：无。
        输出：无。
        作用：根据路径返回 API 数据或静态文件。
        """
        try:
            path = urllib.parse.urlparse(self.path).path

            # API 路由
            if path == "/api/quotes":
                self.handle_get_quotes()
                return

            if path == "/api/tags":
                self.handle_get_tags()
                return

            if path == "/api/authors":
                self.handle_get_authors()
                return

            if path == "/api/keywords":
                self.handle_get_keywords()
                return

            # 兼容旧的 quotes.json
            if path.endswith("quotes.json"):
                self.handle_get_quotes()
                return

            # 静态文件
            if path == "/":
                path = "/index.html"

            file_path = path.lstrip("/")
            if not os.path.exists(file_path):
                self.send_error(404)
                return

            self.send_file(file_path)

        except Exception as error:
            print(f"GET 请求处理失败：{error}")
            send_json_response(self, {"error": "服务器错误"}, 500)

    def do_POST(self):
        """
        处理 POST 请求。
        输入：无。
        输出：无。
        作用：根据路径处理 API 请求。
        """
        try:
            path = urllib.parse.urlparse(self.path).path

            if path == "/api/login":
                self.handle_login()
                return

            if path == "/api/register":
                self.handle_register()
                return

            if path == "/api/quotes":
                self.handle_post_quotes()
                return

            if path == "/api/tags":
                self.handle_post_tags()
                return

            if path == "/api/comments":
                self.handle_post_comments()
                return

            if path == "/api/keywords":
                self.handle_post_keywords()
                return

            send_json_response(self, {"error": "路径不存在"}, 404)

        except Exception as error:
            print(f"POST 请求处理失败：{error}")
            send_json_response(self, {"error": "服务器错误"}, 500)

    def send_file(self, file_path):
        """
        发送静态文件。
        输入：file_path（文件路径）。
        输出：无。
        作用：读取并返回静态文件内容。
        """
        try:
            with open(file_path, "rb") as file:
                content = file.read()

            content_type = "text/html"
            if file_path.endswith(".js"):
                content_type = "application/javascript"
            elif file_path.endswith(".css"):
                content_type = "text/css"
            elif file_path.endswith(".json"):
                content_type = "application/json"

            self.send_response(200)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as error:
            print(f"发送文件失败：{error}")
            self.send_error(500)

    def handle_get_quotes(self):
        """
        获取语录列表。
        输入：无。
        输出：无。
        作用：返回所有语录数据。
        """
        try:
            quotes = load_json_file("quotes.json", [])
            send_json_response(self, quotes, 200)
        except Exception as error:
            print(f"获取语录失败：{error}")
            send_json_response(self, {"error": "获取语录失败"}, 500)

    def handle_get_tags(self):
        """
        获取标签列表。
        输入：无。
        输出：无。
        作用：返回所有标签数据。
        """
        try:
            tags = load_json_file("tags.json", [])
            send_json_response(self, tags, 200)
        except Exception as error:
            print(f"获取标签失败：{error}")
            send_json_response(self, {"error": "获取标签失败"}, 500)

    def handle_get_authors(self):
        """
        获取作者列表。
        输入：无。
        输出：无。
        作用：从语录中提取所有唯一作者。
        """
        try:
            quotes = load_json_file("quotes.json", [])
            authors = set()

            for quote in quotes:
                if "author" in quote:
                    authors.add(quote["author"])

            send_json_response(self, list(authors), 200)
        except Exception as error:
            print(f"获取作者失败：{error}")
            send_json_response(self, {"error": "获取作者失败"}, 500)

    def handle_login(self):
        """
        处理用户登录。
        输入：无。
        输出：无。
        作用：验证用户名密码，创建会话。
        """
        try:
            data = parse_request_body(self)
            if not data:
                send_json_response(self, {"error": "请求数据无效"}, 400)
                return

            username = data.get("username", "").strip()
            password = data.get("password", "").strip()

            if not username or not password:
                send_json_response(self, {"error": "用户名和密码不能为空"}, 400)
                return

            users = load_json_file("users.json", [])
            user = None

            for u in users:
                if u.get("username") == username and u.get("password") == password:
                    user = u
                    break

            if not user:
                send_json_response(self, {"error": "用户名或密码错误"}, 401)
                return

            session_id = create_session(username)
            if not session_id:
                send_json_response(self, {"error": "创建会话失败"}, 500)
                return

            response = {"success": True, "username": username}
            payload = json.dumps(response, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Set-Cookie", f"session={session_id}; Path=/; SameSite=Lax")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(payload)
        except Exception as error:
            print(f"登录失败：{error}")
            send_json_response(self, {"error": "登录失败"}, 500)

    def handle_register(self):
        """
        处理用户注册。
        输入：无。
        输出：无。
        作用：验证邀请码并创建新用户。
        """
        try:
            data = parse_request_body(self)
            if not data:
                send_json_response(self, {"error": "请求数据无效"}, 400)
                return

            username = data.get("username", "").strip()
            password = data.get("password", "").strip()
            invite_code = data.get("inviteCode", "").strip()

            if not username or not password:
                send_json_response(self, {"error": "用户名和密码不能为空"}, 400)
                return

            if invite_code != INVITE_CODE:
                send_json_response(self, {"error": "邀请码错误"}, 403)
                return

            users = load_json_file("users.json", [])

            # 检查用户名是否已存在
            for u in users:
                if u.get("username") == username:
                    send_json_response(self, {"error": "用户名已存在"}, 409)
                    return

            # 创建新用户
            new_user = {
                "username": username,
                "password": password,
                "registerTime": datetime.now().isoformat() + "Z"
            }

            users.append(new_user)

            if not save_json_file("users.json", users):
                send_json_response(self, {"error": "保存用户失败"}, 500)
                return

            # 注册成功后自动登录
            session_id = create_session(username)
            if session_id:
                response = {"success": True, "username": username}
                payload = json.dumps(response, ensure_ascii=False).encode("utf-8")
                self.send_response(201)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Set-Cookie", f"session={session_id}; Path=/; SameSite=Lax")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.end_headers()
                self.wfile.write(payload)
            else:
                send_json_response(self, {"success": True, "username": username}, 201)

        except Exception as error:
            print(f"注册失败：{error}")
            send_json_response(self, {"error": "注册失败"}, 500)

    def handle_post_quotes(self):
        """
        处理添加语录。
        输入：无。
        输出：无。
        作用：验证登录后添加新语录。
        """
        try:
            username = get_session_user(self)
            if not username:
                send_json_response(self, {"error": "请先登录"}, 401)
                return

            data = parse_request_body(self)
            if not data:
                send_json_response(self, {"error": "请求数据无效"}, 400)
                return

            content = data.get("content", "").strip()
            author = data.get("author", "").strip()
            tags = data.get("tags", [])

            if not content:
                send_json_response(self, {"error": "语录内容不能为空"}, 400)
                return

            if not author:
                send_json_response(self, {"error": "作者不能为空"}, 400)
                return

            if not tags or len(tags) == 0:
                send_json_response(self, {"error": "至少选择一个标签"}, 400)
                return

            # 验证标签是否存在
            all_tags = load_json_file("tags.json", [])
            tag_names = [t.get("name") for t in all_tags]

            for tag in tags:
                if tag not in tag_names:
                    send_json_response(self, {"error": f"标签 '{tag}' 不存在"}, 400)
                    return

            quotes = load_json_file("quotes.json", [])

            # 生成新 ID
            max_id = 0
            for q in quotes:
                if q.get("id", 0) > max_id:
                    max_id = q.get("id", 0)

            new_quote = {
                "id": max_id + 1,
                "content": content,
                "author": author,
                "tags": tags,
                "uploader": username,
                "source": "语录集",
                "comments": []
            }

            quotes.append(new_quote)

            if not save_json_file("quotes.json", quotes):
                send_json_response(self, {"error": "保存语录失败"}, 500)
                return

            send_json_response(self, {"success": True, "quote": new_quote}, 201)

        except Exception as error:
            print(f"添加语录失败：{error}")
            send_json_response(self, {"error": "添加语录失败"}, 500)

    def handle_post_tags(self):
        """
        处理添加标签。
        输入：无。
        输出：无。
        作用：验证登录后添加新标签。
        """
        try:
            username = get_session_user(self)
            if not username:
                send_json_response(self, {"error": "请先登录"}, 401)
                return

            data = parse_request_body(self)
            if not data:
                send_json_response(self, {"error": "请求数据无效"}, 400)
                return

            name = data.get("name", "").strip()
            description = data.get("description", "").strip()

            if not name:
                send_json_response(self, {"error": "标签名称不能为空"}, 400)
                return

            tags = load_json_file("tags.json", [])

            # 检查标签是否已存在
            for t in tags:
                if t.get("name") == name:
                    send_json_response(self, {"error": "标签已存在"}, 409)
                    return

            # 生成新 ID
            max_id = 0
            for t in tags:
                if t.get("id", 0) > max_id:
                    max_id = t.get("id", 0)

            new_tag = {
                "id": max_id + 1,
                "name": name,
                "description": description,
                "uploader": username
            }

            tags.append(new_tag)

            if not save_json_file("tags.json", tags):
                send_json_response(self, {"error": "保存标签失败"}, 500)
                return

            send_json_response(self, {"success": True, "tag": new_tag}, 201)

        except Exception as error:
            print(f"添加标签失败：{error}")
            send_json_response(self, {"error": "添加标签失败"}, 500)

    def handle_post_comments(self):
        """
        处理添加评论。
        输入：无。
        输出：无。
        作用：验证登录后为语录添加评论。
        """
        try:
            username = get_session_user(self)
            if not username:
                send_json_response(self, {"error": "请先登录"}, 401)
                return

            data = parse_request_body(self)
            if not data:
                send_json_response(self, {"error": "请求数据无效"}, 400)
                return

            quote_id = data.get("quoteId")
            content = data.get("content", "").strip()

            if quote_id is None:
                send_json_response(self, {"error": "语录ID不能为空"}, 400)
                return

            if not content:
                send_json_response(self, {"error": "评论内容不能为空"}, 400)
                return

            quotes = load_json_file("quotes.json", [])

            quote = None
            for q in quotes:
                if q.get("id") == quote_id:
                    quote = q
                    break

            if not quote:
                send_json_response(self, {"error": "语录不存在"}, 404)
                return

            # 生成评论 ID
            comments = quote.get("comments", [])
            max_comment_id = 0
            for c in comments:
                if c.get("id", 0) > max_comment_id:
                    max_comment_id = c.get("id", 0)

            new_comment = {
                "id": max_comment_id + 1,
                "content": content,
                "commenter": username,
                "time": datetime.now().isoformat() + "Z"
            }

            quote["comments"].append(new_comment)

            if not save_json_file("quotes.json", quotes):
                send_json_response(self, {"error": "保存评论失败"}, 500)
                return

            send_json_response(self, {"success": True, "comment": new_comment}, 201)

        except Exception as error:
            print(f"添加评论失败：{error}")
            send_json_response(self, {"error": "添加评论失败"}, 500)

    def handle_get_keywords(self):
        """
        获取关键字列表。
        输入：无。
        输出：无。
        作用：返回所有关键字数据。
        """
        try:
            keywords = load_json_file("keywords.json", [])
            send_json_response(self, keywords, 200)
        except Exception as error:
            print(f"获取关键字失败：{error}")
            send_json_response(self, {"error": "获取关键字失败"}, 500)

    def handle_post_keywords(self):
        """
        处理添加关键字。
        输入：无。
        输出：无。
        作用：验证登录后添加新关键字。
        """
        try:
            username = get_session_user(self)
            if not username:
                send_json_response(self, {"error": "请先登录"}, 401)
                return

            data = parse_request_body(self)
            if not data:
                send_json_response(self, {"error": "请求数据无效"}, 400)
                return

            keyword = data.get("keyword", "").strip()
            description = data.get("description", "").strip()

            if not keyword:
                send_json_response(self, {"error": "关键字不能为空"}, 400)
                return

            keywords = load_json_file("keywords.json", [])

            # 检查关键字是否已存在
            for k in keywords:
                if k.get("keyword") == keyword:
                    send_json_response(self, {"error": "关键字已存在"}, 409)
                    return

            # 生成新 ID
            max_id = 0
            for k in keywords:
                if k.get("id", 0) > max_id:
                    max_id = k.get("id", 0)

            new_keyword = {
                "id": max_id + 1,
                "keyword": keyword,
                "description": description,
                "uploader": username
            }

            keywords.append(new_keyword)

            if not save_json_file("keywords.json", keywords):
                send_json_response(self, {"error": "保存关键字失败"}, 500)
                return

            send_json_response(self, {"success": True, "keyword": new_keyword}, 201)

        except Exception as error:
            print(f"添加关键字失败：{error}")
            send_json_response(self, {"error": "添加关键字失败"}, 500)

    def log_message(self, format, *args):
        """
        重写日志方法，避免输出过多信息。
        输入：format、args。
        输出：无。
        作用：简化日志输出。
        """
        pass


def get_local_ip():
    """
    获取本机局域网 IP 地址。
    输入：无。
    输出：IP 地址字符串。
    作用：返回本机在局域网中的 IP 地址。
    """
    try:
        # 连接到一个外部地址（不实际发送数据）来获取本机 IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def run_server(host="0.0.0.0", port=8866):
    """
    启动 HTTP 服务。
    输入：host、port。
    输出：无。
    作用：启动本地服务并持续运行。
    """
    try:
        httpd = HTTPServer((host, port), QuotesRequestHandler)
        local_ip = get_local_ip()
        
        print("=" * 60)
        print("服务已启动！")
        print(f"本地访问：http://127.0.0.1:{port}")
        print(f"局域网访问：http://{local_ip}:{port}")
        print(f"邀请码：{INVITE_CODE}")
        print("=" * 60)
        print("提示：如果其他电脑无法访问，请检查：")
        print("  1. 防火墙是否允许端口 {} 的访问".format(port))
        print("  2. 确保其他电脑与当前电脑在同一局域网内")
        print("  3. 使用上述局域网 IP 地址访问")
        print("=" * 60)
        
        httpd.serve_forever()
    except Exception as error:
        print(f"启动服务失败：{error}")


if __name__ == "__main__":
    try:
        run_server()
    except Exception as main_error:
        print(f"服务运行异常：{main_error}")
