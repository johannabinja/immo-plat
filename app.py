import os
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import db, User, Property

basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key-change-it-later'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///real_estate.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
@login_required
def index():
    selected_category = request.args.get('category')
    if selected_category:
        properties = Property.query.filter_by(category=selected_category).all()
    else:
        properties = Property.query.all()
    return render_template('index.html', properties=properties, selected_category=selected_category)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Email ou mot de passe incorrect.')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if user:
            flash('Cette adresse email est déjà utilisée.')
            return redirect(url_for('register'))
            
        new_user = User(email=email, password_hash=generate_password_hash(password))
        
        # First user gets admin rights automatically
        if User.query.count() == 0:
            new_user.is_admin = True
            
        db.session.add(new_user)
        db.session.commit()
        
        login_user(new_user)
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Accès refusé.')
        return redirect(url_for('index'))
    properties = Property.query.all()
    users = User.query.all()
    return render_template('admin_dashboard.html', properties=properties, users=users)

@app.route('/admin/property/add', methods=['POST'])
@login_required
def add_property():
    if not current_user.is_admin:
        return redirect(url_for('index'))
        
    title = request.form.get('title')
    category = request.form.get('category')
    address = request.form.get('address')
    price = request.form.get('price')
    owner_name = request.form.get('owner_name')
    owner_phone = request.form.get('owner_phone')
    
    file = request.files.get('image')
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    else:
        filename = "default.jpg"
        
    new_prop = Property(
        title=title, category=category, address=address, price=float(price),
        owner_name=owner_name, owner_phone=owner_phone, image_filename=filename
    )
    db.session.add(new_prop)
    db.session.commit()
    flash('Appartement ajouté avec succès.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/property/delete/<int:id>')
@login_required
def delete_property(id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    prop = Property.query.get_or_404(id)
    db.session.delete(prop)
    db.session.commit()
    flash('Appartement supprimé.')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/user/toggle/<int:id>')
@login_required
def toggle_admin(id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    user = User.query.get_or_404(id)
    if user.id != current_user.id:
        user.is_admin = not user.is_admin
        db.session.commit()
        flash('Droits administrateur modifiés.')
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
