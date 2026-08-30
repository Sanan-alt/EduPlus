from flask import Flask

def create_app():
    app=Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config['SECRET_KEY']='spas-academic-demo-change-me'
    app.config['MAX_CONTENT_LENGTH']=10*1024*1024
    from .routes import bp
    app.register_blueprint(bp)
    return app
