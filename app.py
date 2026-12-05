
import os
import secrets


from datetime import datetime, timezone

from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename



# ==========================================
# 1. FLASK CONFIGURATION
# ==========================================

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///gbv.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "uploads")
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

db = SQLAlchemy(app)

ALLOWED_EXTENSIONS = {"mp4", "mov", "webm"}

LANGUAGES = [
    "Amharic",
    "Afaan Oromo",
    "Somali",
    "Tigrinya",
    "Afar"
]

CHANNELS = [
    "Digital Screens",
    "Customer Communication",
    "Social Media",
    "Call Center",
    "Partner Mobile App"
]


# ==========================================
# 2. DATABASE MODELS
# ==========================================

# VIDEO MODEL

class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    language = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    approved = db.Column(db.Boolean, default=False)


# AWARENESS MESSAGE MODEL

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    content = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    content_type = db.Column(db.String(50), nullable=False)
    approved = db.Column(db.Boolean, default=False)

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


# ORGANIZATION MODEL

class Organization(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    organization_type = db.Column(db.String(100))
    active = db.Column(db.Boolean, default=True)


# CAMPAIGN MODEL

class Campaign(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    start_date = db.Column(db.String(50))
    end_date = db.Column(db.String(50))
    status = db.Column(db.String(50), default="Draft")


# VIDEO BROADCAST MODEL

class Broadcast(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    campaign_id = db.Column(
        db.Integer,
        db.ForeignKey("campaign.id"),
        nullable=False
    )

    video_id = db.Column(
        db.Integer,
        db.ForeignKey("video.id"),
        nullable=False
    )

    organization_id = db.Column(
        db.Integer,
        db.ForeignKey("organization.id"),
        nullable=False
    )

    channel = db.Column(db.String(100), nullable=False)
    scheduled_at = db.Column(db.String(50))
    status = db.Column(db.String(50), default="Pending")

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


# TEXT MESSAGE DISTRIBUTION MODEL

class MessageDistribution(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    message_id = db.Column(
        db.Integer,
        db.ForeignKey("message.id"),
        nullable=False
    )

    organization_id = db.Column(
        db.Integer,
        db.ForeignKey("organization.id"),
        nullable=False
    )

    channel = db.Column(db.String(100), nullable=False)
    scheduled_at = db.Column(db.String(50))

    status = db.Column(db.String(50), default="Pending")

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )


# ==========================================
# 3. HOME
# ==========================================

@app.route("/")
def home():
    return jsonify({
        "message": "GBV Awareness Broadcasting Platform is running!",
        "languages": LANGUAGES,
        "channels": CHANNELS
    })


# ==========================================
# 4. VIDEO APIs
# ==========================================

# UPLOAD VIDEO

@app.route("/api/videos", methods=["POST"])
def upload_video():

    file = request.files.get("video")

    if not file or not file.filename:
        return jsonify({"error": "Video file required"}), 400

    filename = secure_filename(file.filename)

    if "." not in filename or filename.rsplit(".", 1)[1].lower() not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Invalid video format"}), 400

    title = request.form.get("title", "").strip()
    language = request.form.get("language", "").strip()
    category = request.form.get("category", "").strip()

    if not all([title, language, category]):
        return jsonify({"error": "Missing video information"}), 400

    if language not in LANGUAGES:
        return jsonify({"error": "Unsupported language"}), 400

    unique_name = secrets.token_hex(8) + "_" + filename

    file.save(
        os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    )

    video = Video(
        title=title,
        language=language,
        category=category,
        filename=unique_name
    )

    db.session.add(video)
    db.session.commit()

    return jsonify({
        "message": "Video uploaded successfully",
        "video_id": video.id,
        "approval_status": "Pending"
    }), 201


# LIST VIDEOS

@app.route("/api/videos", methods=["GET"])
def get_videos():

    videos = Video.query.all()

    return jsonify([{
        "id": v.id,
        "title": v.title,
        "language": v.language,
        "category": v.category,
        "approved": v.approved
    } for v in videos])


# APPROVE VIDEO

@app.route("/api/videos/<int:video_id>/approve", methods=["POST"])
def approve_video(video_id):

    video = db.session.get(Video, video_id)

    if video is None:
        return jsonify({"error": "Video not found"}), 404

    video.approved = True
    db.session.commit()

    return jsonify({"message": "Video approved"})


# DOWNLOAD APPROVED VIDEO

@app.route("/api/videos/<int:video_id>/download", methods=["GET"])
def download_video(video_id):

    video = db.session.get(Video, video_id)

    if video is None or not video.approved:
        return jsonify({"error": "Video unavailable"}), 404

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        video.filename,
        as_attachment=True
    )


# ==========================================
# 5. AWARENESS MESSAGE APIs
# ==========================================

# CREATE MESSAGE

@app.route("/api/messages", methods=["POST"])
def create_message():

    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    content = data.get("content", "").strip()
    language = data.get("language", "").strip()
    category = data.get("category", "").strip()
    content_type = data.get("content_type", "").strip()

    if not all([title, content, language, category, content_type]):
        return jsonify({"error": "All fields are required"}), 400

    if language not in LANGUAGES:
        return jsonify({"error": "Unsupported language"}), 400

    if content_type not in [
        "SMS",
        "Call Center Script",
        "General"
    ]:
        return jsonify({"error": "Invalid content type"}), 400

    message = Message(
        title=title,
        content=content,
        language=language,
        category=category,
        content_type=content_type
    )

    db.session.add(message)
    db.session.commit()

    return jsonify({
        "message": "Awareness message created successfully",
        "message_id": message.id,
        "approved": message.approved
    }), 201


# LIST MESSAGES

@app.route("/api/messages", methods=["GET"])
def get_messages():

    messages = Message.query.all()

    return jsonify([{
        "id": m.id,
        "title": m.title,
        "content": m.content,
        "language": m.language,
        "category": m.category,
        "content_type": m.content_type,
        "approved": m.approved
    } for m in messages])


# APPROVE MESSAGE

@app.route("/api/messages/<int:message_id>/approve", methods=["POST"])
def approve_message(message_id):

    message = db.session.get(Message, message_id)

    if message is None:
        return jsonify({"error": "Message not found"}), 404

    message.approved = True
    db.session.commit()

    return jsonify({
        "message": "Awareness message approved",
        "message_id": message.id
    })


# ==========================================
# 6. ORGANIZATION APIs
# ==========================================

# REGISTER ORGANIZATION

@app.route("/api/organizations", methods=["POST"])
def add_organization():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    organization_type = data.get("organization_type", "").strip()

    if not name:
        return jsonify({"error": "Organization name required"}), 400

    organization = Organization(
        name=name,
        organization_type=organization_type
    )

    db.session.add(organization)
    db.session.commit()

    return jsonify({
        "message": "Organization registered",
        "organization_id": organization.id
    }), 201


# LIST ORGANIZATIONS

@app.route("/api/organizations", methods=["GET"])
def get_organizations():

    organizations = Organization.query.all()

    return jsonify([{
        "id": o.id,
        "name": o.name,
        "type": o.organization_type,
        "active": o.active
    } for o in organizations])


# ==========================================
# 7. CAMPAIGN APIs
# ==========================================

# CREATE CAMPAIGN

@app.route("/api/campaigns", methods=["POST"])
def create_campaign():

    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()

    if not title:
        return jsonify({"error": "Campaign title required"}), 400

    campaign = Campaign(
        title=title,
        description=data.get("description", ""),
        start_date=data.get("start_date"),
        end_date=data.get("end_date"),
        status="Active"
    )

    db.session.add(campaign)
    db.session.commit()

    return jsonify({
        "message": "Campaign created",
        "campaign_id": campaign.id
    }), 201


# LIST CAMPAIGNS

@app.route("/api/campaigns", methods=["GET"])
def get_campaigns():

    campaigns = Campaign.query.all()

    return jsonify([{
        "id": c.id,
        "title": c.title,
        "description": c.description,
        "status": c.status
    } for c in campaigns])


# ==========================================
# 8. VIDEO BROADCAST APIs
# ==========================================

# CREATE VIDEO BROADCAST

@app.route("/api/broadcasts", methods=["POST"])
def create_broadcast():

    data = request.get_json(silent=True) or {}

    campaign = db.session.get(Campaign, data.get("campaign_id"))
    video = db.session.get(Video, data.get("video_id"))

    organization = db.session.get(
        Organization,
        data.get("organization_id")
    )

    channel = data.get("channel")

    if not campaign or not video or not organization:
        return jsonify({
            "error": "Invalid campaign, video or organization"
        }), 404

    if not video.approved:
        return jsonify({"error": "Video must be approved first"}), 400

    if not organization.active:
        return jsonify({"error": "Organization is inactive"}), 400

    if channel not in CHANNELS:
        return jsonify({"error": "Invalid broadcasting channel"}), 400

    broadcast = Broadcast(
        campaign_id=campaign.id,
        video_id=video.id,
        organization_id=organization.id,
        channel=channel,
        scheduled_at=data.get("scheduled_at"),
        status="Pending"
    )

    db.session.add(broadcast)
    db.session.commit()

    return jsonify({
        "message": "Broadcast scheduled successfully",
        "broadcast_id": broadcast.id,
        "status": broadcast.status
    }), 201


# VIEW VIDEO BROADCASTS

@app.route("/api/broadcasts", methods=["GET"])
def get_broadcasts():

    broadcasts = Broadcast.query.all()

    return jsonify([{
        "id": b.id,
        "campaign_id": b.campaign_id,
        "video_id": b.video_id,
        "organization_id": b.organization_id,
        "channel": b.channel,
        "scheduled_at": b.scheduled_at,
        "status": b.status
    } for b in broadcasts])


# ==========================================
# 9. MESSAGE DISTRIBUTION APIs
# ==========================================

# SCHEDULE MESSAGE DISTRIBUTION

@app.route("/api/message-distributions", methods=["POST"])
def distribute_message():

    data = request.get_json(silent=True) or {}

    message = db.session.get(Message, data.get("message_id"))

    organization = db.session.get(
        Organization,
        data.get("organization_id")
    )

    channel = data.get("channel")

    if not message or not organization:
        return jsonify({
            "error": "Invalid message or organization"
        }), 404

    if not message.approved:
        return jsonify({
            "error": "Message must be approved first"
        }), 400

    if not organization.active:
        return jsonify({
            "error": "Organization is inactive"
        }), 400

    if channel not in CHANNELS:
        return jsonify({"error": "Invalid channel"}), 400

    distribution = MessageDistribution(
        message_id=message.id,
        organization_id=organization.id,
        channel=channel,
        scheduled_at=data.get("scheduled_at"),
        status="Pending"
    )

    db.session.add(distribution)
    db.session.commit()

    return jsonify({
        "message": "Message distribution scheduled",
        "distribution_id": distribution.id,
        "status": distribution.status
    }), 201


# VIEW MESSAGE DISTRIBUTIONS

@app.route("/api/message-distributions", methods=["GET"])
def get_message_distributions():

    distributions = MessageDistribution.query.all()

    return jsonify([{
        "id": d.id,
        "message_id": d.message_id,
        "organization_id": d.organization_id,
        "channel": d.channel,
        "scheduled_at": d.scheduled_at,
        "status": d.status
    } for d in distributions])


# UPDATE DISTRIBUTION STATUS

@app.route("/api/message-distributions/<int:distribution_id>/status",
           methods=["PATCH"])
def update_distribution_status(distribution_id):

    distribution = db.session.get(
        MessageDistribution,
        distribution_id
    )

    if distribution is None:
        return jsonify({"error": "Distribution not found"}), 404

    data = request.get_json(silent=True) or {}
    status = data.get("status")

    allowed_statuses = [
        "Pending",
        "Sent",
        "Delivered",
        "Failed"
    ]

    if status not in allowed_statuses:
        return jsonify({"error": "Invalid status"}), 400

    distribution.status = status
    db.session.commit()

    return jsonify({
        "message": "Distribution status updated",
        "distribution_id": distribution.id,
        "status": distribution.status
    })


# ==========================================
# 10. INITIALIZE DATABASE
# ==========================================

with app.app_context():
    db.create_all()


# ==========================================
# 11. RUN SERVER
# ==========================================

@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/portal")
def portal():
    return render_template("dashboard.html")


if __name__ == "__main__":
    app.run(debug=True)