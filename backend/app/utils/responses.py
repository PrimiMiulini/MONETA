"""Helpers that keep every JSON response in the same shape."""
from flask import jsonify


def success_response(data=None, message=None, status_code=200):
    body = {"success": True, "data": data}
    if message:
        body["message"] = message
    return jsonify(body), status_code


def error_response(code, message, status_code, details=None):
    body = {"success": False, "error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return jsonify(body), status_code
