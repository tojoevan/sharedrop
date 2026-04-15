"""
ShareDrop Models - SQLite Database Operations
"""
import sqlite3
import re
from datetime import datetime
from config import DATABASE_PATH, ADMIN_USERNAME, ADMIN_PASSWORD

def get_db():
    """Get database connection with Row factory"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database and create tables"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Create tables
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS shares (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT DEFAULT 'link',
            title TEXT,
            url TEXT,
            description TEXT,
            content TEXT,
            image_url TEXT,
            tags TEXT,
            view_count INTEGER DEFAULT 0,
            is_published INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        
        CREATE INDEX IF NOT EXISTS idx_shares_type ON shares(type);
        CREATE INDEX IF NOT EXISTS idx_shares_tags ON shares(tags);
        CREATE INDEX IF NOT EXISTS idx_shares_created ON shares(created_at DESC);
    ''')
    
    conn.commit()
    conn.close()

def create_admin():
    """Create default admin user"""
    import hashlib
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if admin exists
    cursor.execute('SELECT id FROM users WHERE username = ?', (ADMIN_USERNAME,))
    if not cursor.fetchone():
        # Create admin with simple hash (for demo)
        password_hash = hashlib.sha256(ADMIN_PASSWORD.encode()).hexdigest()
        cursor.execute(
            'INSERT INTO users (username, password, is_admin) VALUES (?, ?, 1)',
            (ADMIN_USERNAME, password_hash)
        )
        conn.commit()
    
    conn.close()

class Share:
    """Share model operations"""
    
    @staticmethod
    def get_all(page=1, per_page=20, tag=None, search=None):
        """Get shares with pagination"""
        conn = get_db()
        cursor = conn.cursor()
        
        where = ['is_published = 1']
        params = []
        
        if tag:
            where.append("tags LIKE ?")
            params.append(f'%{tag}%')
        
        if search:
            where.append("(title LIKE ? OR description LIKE ? OR content LIKE ?)")
            params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])
        
        where_clause = ' AND '.join(where) if where else '1=1'
        
        # Count total
        cursor.execute(f'SELECT COUNT(*) FROM shares WHERE {where_clause}', params)
        total = cursor.fetchone()[0]
        
        # Get paginated results
        offset = (page - 1) * per_page
        cursor.execute(f'''
            SELECT * FROM shares 
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        ''', params + [per_page, offset])
        
        shares = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return shares, total
    
    @staticmethod
    def get_by_id(id):
        """Get share by ID"""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shares WHERE id = ?', (id,))
        share = cursor.fetchone()
        conn.close()
        return dict(share) if share else None
    
    @staticmethod
    def create(type='link', title='', url='', description='', content='', tags='', image_url=''):
        """Create new share"""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO shares (type, title, url, description, content, tags, image_url)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (type, title, url, description, content, tags, image_url))
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return new_id
    
    @staticmethod
    def update(id, title='', url='', description='', content='', tags='', image_url='', type='link'):
        """Update share"""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE shares SET 
                type=?, title=?, url=?, description=?, content=?, tags=?, image_url=?,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        ''', (type, title, url, description, content, tags, image_url, id))
        conn.commit()
        conn.close()
    
    @staticmethod
    def delete(id):
        """Delete share"""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM shares WHERE id = ?', (id,))
        conn.commit()
        conn.close()
    
    @staticmethod
    def get_all_tags():
        """Get all tags with count"""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT tags FROM shares WHERE is_published = 1 AND tags IS NOT NULL AND tags != ''
        ''')
        tags_count = {}
        for row in cursor.fetchall():
            if row['tags']:
                for tag in row['tags'].split(','):
                    tag = tag.strip()
                    if tag:
                        tags_count[tag] = tags_count.get(tag, 0) + 1
        
        # Sort by count desc
        sorted_tags = sorted(tags_count.items(), key=lambda x: -x[1])
        conn.close()
        return sorted_tags

class User:
    """User model operations"""
    
    @staticmethod
    def authenticate(username, password):
        """Authenticate user"""
        import hashlib
        conn = get_db()
        cursor = conn.cursor()
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        cursor.execute(
            'SELECT * FROM users WHERE username = ? AND password = ?',
            (username, password_hash)
        )
        user = cursor.fetchone()
        conn.close()
        return dict(user) if user else None
    
    @staticmethod
    def get_by_id(id):
        """Get user by ID"""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (id,))
        user = cursor.fetchone()
        conn.close()
        return dict(user) if user else None

class Setting:
    """Settings model operations"""
    
    @staticmethod
    def get(key, default=''):
        """Get setting value"""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
        row = cursor.fetchone()
        conn.close()
        return row['value'] if row else default
    
    @staticmethod
    def set(key, value):
        """Set setting value"""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)
        ''', (key, value))
        conn.commit()
        conn.close()
