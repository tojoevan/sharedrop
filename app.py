"""
ShareDrop Flask Application
极简灵感归档平台
"""
import os
import sys
from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import SECRET_KEY, PER_PAGE, ADMIN_USERNAME, ADMIN_PASSWORD
from models import init_db, create_admin, Share, User, Setting

app = Flask(__name__)
app.secret_key = SECRET_KEY

# Initialize database
init_db()
create_admin()

# ============ Template Context ============

@app.context_processor
def inject_globals():
    """Inject global variables into templates"""
    user = None
    if session.get('user_id'):
        user = User.get_by_id(session.get('user_id'))

    # 按首字母分组（A-Z + 文 + #）
    ORDER = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ文#'
    raw = Share.get_all_tags()  # 全量标签
    groups = {}
    for tag, count in raw:
        first = tag[0].upper()
        if first.isalpha():
            key = first
        elif first.isdigit():
            key = '#'
        else:
            key = '文'
        groups.setdefault(key, []).append((tag, count))

    # 按 ORDER 排序
    tag_letter_groups = sorted(groups.items(), key=lambda x: (ORDER.index(x[0]) if x[0] in ORDER else 99, x[0]))

    return {
        'site_name': 'ShareDrop',
        'site_name_cn': '享印',
        'current_user': user,
        'admin_username': ADMIN_USERNAME,
        'all_tags_raw': raw,
        'tag_letter_groups': tag_letter_groups,
    }

# ============ Decorators ============

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('user_id'):
            flash('请先登录', 'error')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('user_id'):
            return redirect(url_for('login'))
        user = User.get_by_id(session.get('user_id'))
        if not user or not user.get('is_admin'):
            flash('需要管理员权限', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# ============ Public Routes ============

@app.route('/')
def index():
    """Homepage - Share list"""
    page = request.args.get('page', 1, type=int)
    tag = request.args.get('tag', '')
    search = request.args.get('q', '')
    
    shares, total = Share.get_all(
        page=page,
        per_page=PER_PAGE,
        tag=tag if tag else None,
        search=search if search else None
    )
    
    return render_template('index.html', 
        shares=shares,
        total=total,
        page=page,
        per_page=PER_PAGE,
        current_tag=tag,
        search=search
    )

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        user = User.authenticate(username, password)
        if user:
            session['user_id'] = user['id']
            session['is_admin'] = user.get('is_admin', 0)
            flash('登录成功', 'success')
            next_url = request.args.get('next') or url_for('index')
            return redirect(next_url)
        else:
            flash('用户名或密码错误', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    flash('已退出登录', 'success')
    return redirect(url_for('index'))

# ============ Share Routes ============

@app.route('/new', methods=['GET', 'POST'])
@admin_required
def new_share():
    """Create new share"""
    if request.method == 'POST':
        share_type = request.form.get('type', 'link')
        title = request.form.get('title', '').strip()
        url = request.form.get('url', '').strip()
        description = request.form.get('description', '').strip()
        content = request.form.get('content', '').strip()
        tags = request.form.get('tags', '').strip()
        image_url = request.form.get('image_url', '').strip()
        
        # Auto-detect type from content
        if url.startswith('http://') or url.startswith('https://'):
            share_type = 'link'
        elif content:
            share_type = 'idea'
        
        Share.create(
            type=share_type,
            title=title,
            url=url,
            description=description,
            content=content,
            tags=tags,
            image_url=image_url
        )
        flash('分享已创建', 'success')
        return redirect(url_for('index'))
    
    return render_template('share_new.html')

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_share(id):
    """Edit share"""
    share = Share.get_by_id(id)
    if not share:
        flash('分享不存在', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        url = request.form.get('url', '').strip()
        description = request.form.get('description', '').strip()
        content = request.form.get('content', '').strip()
        tags = request.form.get('tags', '').strip()
        image_url = request.form.get('image_url', '').strip()
        share_type = request.form.get('type', 'link')
        
        Share.update(
            id=id,
            title=title,
            url=url,
            description=description,
            content=content,
            tags=tags,
            image_url=image_url,
            type=share_type
        )
        flash('分享已更新', 'success')
        return redirect(url_for('index'))
    
    return render_template('share_edit.html', share=share)

@app.route('/delete/<int:id>')
@admin_required
def delete_share(id):
    """Delete share"""
    Share.delete(id)
    flash('分享已删除', 'success')
    return redirect(url_for('index'))

# ============ Admin Routes ============

@app.route('/admin')
@admin_required
def admin():
    """Admin dashboard"""
    all_shares, total = Share.get_all(page=1, per_page=100)
    return render_template('admin.html', shares=all_shares, total=total)

# ============ Main ============

if __name__ == '__main__':
    print(f"\n🚀 ShareDrop 享印 启动中...")
    print(f"   访问地址: http://127.0.0.1:5003")
    print(f"   管理账号: {ADMIN_USERNAME}")
    print(f"   管理密码: {ADMIN_PASSWORD}")
    print(f"\n   按 Ctrl+C 停止服务\n")
    
    app.run(host='0.0.0.0', port=5003, debug=True)
