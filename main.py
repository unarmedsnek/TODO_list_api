from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import ForeignKey, relationship
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required, JWTManager


app = Flask("__name__")

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///blog_database.db"
app.config["JWT_SECRET_KEY"] = "testtestest"  # Change this!
jwt = JWTManager(app)

db = SQLAlchemy()
db.init_app(app)

class users(db.Model):
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    password = Column(String, nullable=False)
    
    todos = relationship("todo", backref="users_id")
    
    def to_dict(self):
        return{
            "name": self.name,
            "email": self.email,
            "password": self.password
        }
        
class todo(db.Model):
    id = Column(Integer, primary_key=True)
    users_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    
    def to_dict(self):
        return{
            "id": self.specific_id,
            "title": self.title,
            "description": self.description
        }
        

with app.app_context():
    db.create_all()
    
@app.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    
    if not users.query.filter_by(email=data["email"]).first():
        hashed_pass = generate_password_hash(data["password"])
        
        new_person = users(name=data["name"], email=data["email"], password=hashed_pass)
        
        db.session.add(new_person)
        db.session.commit()
        
        access_token = create_access_token(identity=data["email"])
        
        return jsonify(access_token=access_token), 200
        
    else:
        return jsonify({"error": "email already in use"}), 409
    
    
@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    
    user = users.query.filter_by(email=data["email"]).first()
    
    if user:
        if check_password_hash(user.password, data["password"]):
            
            access_token = create_access_token(identity=user.id)
        
            return jsonify(access_token=access_token), 200
        else:
            return jsonify({"error": "worng password"}), 401
    else:
        return jsonify({"error": "user not found"}), 404


@app.route("/todos", methods=["POST"])
@jwt_required()
def create_todo():
    data = request.get_json()
    current_user_id = get_jwt_identity()
    
    count= todo.query.filter_by(user_id=user).count()
    
    new_todo = todo(user_id=current_user_id, title=data["title"], description=data["description"])
    
    db.session.add(new_todo)
    db.session.commit()
    
    return jsonify(new_todo.to_dict()), 200


@app.route("/todos/<int:todo_id>", methods=["PUT"])
@jwt_required()
def update_todo(todo_id):
    data = request.get_json()
    
    current_user_id = get_jwt_identity()
    current_todo = todo.query.get(todo_id)
    
    if current_user_id == current_todo.users_id:
        
        current_todo.title = data["title"]
        current_todo.description = data["description"]
        
        db.session.commit()
        return jsonify(current_todo.to_dict()), 200
    else:
        return jsonify({"Error": "Forbidden"}), 403
    

@app.route("/todos/<int:todo_id>", methods=["DELETE"])
@jwt_required
def delete_todo(todo_id):
    current_todo = todo.query.get(todo_id)
    
    current_user_id = get_jwt_identity()
    
    if current_user_id == current_todo.users_id:
        
        db.session.delete(current_todo)
        db.session.commit()
        
        return 204
    else:
        return jsonify({"Error": "Forbidden"}), 403