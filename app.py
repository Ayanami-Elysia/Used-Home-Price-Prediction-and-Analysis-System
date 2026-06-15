from flask import Flask, render_template, request, redirect, url_for, jsonify, session
from Controller.UserAPI import *
from Controller.HouseAPI import house_api
from Controller.PredictAPI import predict_api
from Controller.UserPortalAPI import user_portal_api
from Controller.AnalystAPI import analyst_api
from flask_cors import CORS
import hashlib
import os

app = Flask(__name__)
# 设置 secret_key 来保证 session 的安全性
app.secret_key = os.urandom(24)  # 使用随机生成的 24 字节密钥
CORS(app)
app.register_blueprint(user_api, url_prefix='/user')
app.register_blueprint(house_api, url_prefix='/house')
app.register_blueprint(predict_api, url_prefix='/predict')
app.register_blueprint(user_portal_api, url_prefix='/userportal')
app.register_blueprint(analyst_api, url_prefix='/analystapi')



@app.route('/')
def index():
    return render_template("Home.html")

@app.route('/login')
def login():
    return render_template("login.html")

@app.route('/register')
def register():
    return render_template("register.html")

@app.route('/test')
def test():
    return render_template("test.html")

@app.route('/adminHome')
def adminHome():  # put application's code here
    return render_template("base.html")

@app.route('/User')
def User():  # put application's code here
    
    return render_template("userlist.html")

@app.route('/Admin')
def Admin():  # put application's code here

    return render_template("adminlist.html")

@app.route('/adduser')
def adduser():  # put application's code here
    return render_template("adduser.html")

@app.route('/addadmin')
def addadmin():  # put application's code here
    return render_template("addadmin.html")

@app.route('/profile')
def profile():  # put application's code here
    return render_template("frontend/profile.html")

@app.route('/userportal')
def user_portal_page():
    if session.get('logged_in') and session.get('role_key') == 'analyst':
        return redirect(url_for('analyst_portal_page'))
    return render_template("frontend/user_portal.html")

@app.route('/analyst')
def analyst_portal_page():
    return render_template("frontend/analyst_portal.html")

@app.route('/houselist')
def houselist():
    return render_template("houselist.html")

@app.route('/addhouse')
def addhouse():
    return render_template("addhouse.html")

@app.route('/houseanalysis')
def houseanalysis():
    return render_template("houseanalysis.html")

@app.route('/dashboard')
def dashboard():
    return render_template("dashboard.html")

@app.route('/pricefactor')
def pricefactor():
    return render_template("pricefactor.html")

@app.route('/predict')
def predict_page():
    return render_template("predict.html")

@app.route('/propertyanalysis')
def propertyanalysis():
    return render_template("propertyanalysis.html")



if __name__ == '__main__':
    app.run(debug=True)

