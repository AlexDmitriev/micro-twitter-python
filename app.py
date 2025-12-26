from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime
from config import Config
from models import db, User, Tweet, Reply

app = Flask(__name__)
app.config.from_object(Config)

# Инициализация расширений
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите в систему для доступа к этой странице.'
login_manager.login_message_category = 'info'


@login_manager.user_loader
def load_user(user_id):
    """Загрузка пользователя для Flask-Login"""
    return User.query.get(int(user_id))


def create_tables():
    """Создание таблиц базы данных"""
    with app.app_context():
        db.create_all()


# ==================== АУТЕНТИФИКАЦИЯ ====================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Регистрация нового пользователя"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        password_confirmation = request.form.get('password_confirmation', '')
        
        errors = []
        
        # Валидация на сервере
        if not username or len(username) < 3:
            errors.append('Имя пользователя должно содержать минимум 3 символа')
        if not email or '@' not in email:
            errors.append('Введите корректный email')
        if not password or len(password) < 6:
            errors.append('Пароль должен содержать минимум 6 символов')
        if password != password_confirmation:
            errors.append('Пароли не совпадают')
        
        # Проверка уникальности
        if User.query.filter_by(username=username).first():
            errors.append('Пользователь с таким именем уже существует')
        if User.query.filter_by(email=email).first():
            errors.append('Пользователь с таким email уже существует')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('auth/register.html')
        
        # Создание пользователя
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('Регистрация успешна! Добро пожаловать!', 'success')
        login_user(user)
        return redirect(url_for('index'))
    
    return render_template('auth/register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Аутентификация пользователя"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        login_input = request.form.get('login', '').strip()
        password = request.form.get('password', '')
        
        # Поиск пользователя по username или email
        user = User.query.filter(
            (User.username == login_input) | (User.email == login_input)
        ).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Вы успешно вошли в систему!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('Неверное имя пользователя/email или пароль', 'error')
    
    return render_template('auth/login.html')


@app.route('/logout')
@login_required
def logout():
    """Выход из системы"""
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))


# ==================== ГЛАВНАЯ СТРАНИЦА И ПОИСК ====================

@app.route('/')
def index():
    """Главная страница с лентой твитов"""
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('q', '').strip()
    
    query = Tweet.query
    
    # Поиск по содержимому твитов
    if search_query:
        query = query.filter(Tweet.content.like(f'%{search_query}%'))
    
    # Сортировка по дате создания (новые сверху)
    tweets = query.order_by(Tweet.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('index.html', tweets=tweets, search_query=search_query)


@app.route('/search')
def search_tweets():
    """Поиск по твитам"""
    query = request.args.get('q', '').strip()
    return redirect(url_for('index', q=query))


# ==================== УПРАВЛЕНИЕ ТВИТАМИ ====================

@app.route('/tweet/new', methods=['GET', 'POST'])
@login_required
def create_tweet():
    """Создание нового твита"""
    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        
        if not content:
            flash('Твит не может быть пустым', 'error')
            return render_template('tweet/create.html')
        
        if len(content) > 280:
            flash('Твит не может содержать более 280 символов', 'error')
            return render_template('tweet/create.html', content=content)
        
        tweet = Tweet(content=content, user_id=current_user.id)
        db.session.add(tweet)
        db.session.commit()
        
        flash('Твит успешно опубликован!', 'success')
        return redirect(url_for('index'))
    
    return render_template('tweet/create.html')


@app.route('/tweet/<int:tweet_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_tweet(tweet_id):
    """Редактирование твита"""
    tweet = Tweet.query.get_or_404(tweet_id)
    
    # Проверка прав доступа
    if tweet.user_id != current_user.id:
        flash('У вас нет прав для редактирования этого твита', 'error')
        return redirect(url_for('tweet_detail', tweet_id=tweet_id))
    
    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        
        if not content:
            flash('Твит не может быть пустым', 'error')
            return render_template('tweet/edit.html', tweet=tweet)
        
        if len(content) > 280:
            flash('Твит не может содержать более 280 символов', 'error')
            return render_template('tweet/edit.html', tweet=tweet)
        
        tweet.content = content
        tweet.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Твит успешно обновлен!', 'success')
        return redirect(url_for('tweet_detail', tweet_id=tweet_id))
    
    return render_template('tweet/edit.html', tweet=tweet)


@app.route('/tweet/<int:tweet_id>/delete', methods=['POST'])
@login_required
def delete_tweet(tweet_id):
    """Удаление твита"""
    tweet = Tweet.query.get_or_404(tweet_id)
    
    # Проверка прав доступа
    if tweet.user_id != current_user.id:
        flash('У вас нет прав для удаления этого твита', 'error')
        return redirect(url_for('tweet_detail', tweet_id=tweet_id))
    
    db.session.delete(tweet)
    db.session.commit()
    
    flash('Твит успешно удален', 'success')
    return redirect(url_for('index'))


# ==================== ДЕТАЛЬНЫЙ ПРОСМОТР ТВИТА ====================

@app.route('/t/<int:tweet_id>')
def tweet_detail(tweet_id):
    """Страница твита с ответами"""
    tweet = Tweet.query.get_or_404(tweet_id)
    replies = Reply.query.filter_by(tweet_id=tweet_id).order_by(Reply.created_at.asc()).all()
    return render_template('tweet/detail.html', tweet=tweet, replies=replies)


@app.route('/tweet/<int:tweet_id>/reply', methods=['POST'])
@login_required
def reply_to_tweet(tweet_id):
    """Добавление ответа на твит"""
    tweet = Tweet.query.get_or_404(tweet_id)
    
    content = request.form.get('content', '').strip()
    
    if not content:
        flash('Ответ не может быть пустым', 'error')
        return redirect(url_for('tweet_detail', tweet_id=tweet_id))
    
    if len(content) > 280:
        flash('Ответ не может содержать более 280 символов', 'error')
        return redirect(url_for('tweet_detail', tweet_id=tweet_id))
    
    reply = Reply(content=content, user_id=current_user.id, tweet_id=tweet_id)
    db.session.add(reply)
    db.session.commit()
    
    flash('Ответ успешно добавлен!', 'success')
    return redirect(url_for('tweet_detail', tweet_id=tweet_id))


# ==================== ПРОФИЛЬ ПОЛЬЗОВАТЕЛЯ ====================

@app.route('/user/<username>')
def user_profile(username):
    """Страница профиля пользователя"""
    user = User.query.filter_by(username=username).first_or_404()
    page = request.args.get('page', 1, type=int)
    
    tweets = Tweet.query.filter_by(user_id=user.id).order_by(
        Tweet.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    # Подсчет общего количества ответов пользователя
    total_replies = Reply.query.filter_by(user_id=user.id).count()
    
    is_owner = current_user.is_authenticated and current_user.id == user.id
    
    return render_template('user/profile.html', profile_user=user, tweets=tweets, 
                         total_replies=total_replies, is_owner=is_owner)


if __name__ == '__main__':
    create_tables()
    app.run(debug=True)

