from flask import Flask, render_template, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import validators, random, string

app = Flask(__name__)
app.secret_key = "secret123"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(9), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class URL(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    original_url = db.Column(db.String(500), nullable=False)
    short_code = db.Column(db.String(10), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

# ---------------- HELPERS ----------------

def generate_short():
    return ''.join(random.choices(string.ascii_letters + string.digits, k=6))

def logged_in():
    return 'user_id' in session

# ---------------- ROUTES ----------------

@app.route('/')
def home():
    return render_template('home.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if len(username) < 5 or len(username) > 9:
            flash("Username must be between 5 to 9 characters long")
            return redirect('/signup')

        if User.query.filter_by(username=username).first():
            flash("This username already exists")
            return redirect('/signup')

        user = User(username=username, password=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()

        flash("Signup successful! Please login.")
        return redirect('/login')

    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()

        if user and check_password_hash(user.password, request.form['password']):
            session['user_id'] = user.id
            return redirect('/dashboard')

        flash("Invalid username or password")

    return render_template('login.html')

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if not logged_in():
        return redirect('/login')

    short_url = None

    if request.method == 'POST':
        original = request.form['url']

        if validators.url(original):
            code = generate_short()
            db.session.add(URL(
                original_url=original,
                short_code=code,
                user_id=session['user_id']
            ))
            db.session.commit()
            short_url = request.host_url + code
        else:
            flash("Invalid URL")

    urls = URL.query.filter_by(user_id=session['user_id']).all()
    return render_template('dashboard.html', short_url=short_url, urls=urls)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/<code>')
def redirect_url(code):
    url = URL.query.filter_by(short_code=code).first_or_404()
    return redirect(url.original_url)

# ---------------- MAIN ----------------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
