"""
Tests for the Mergington High School Activities API
"""

import pytest
from fastapi.testclient import TestClient
from src.app import app


client = TestClient(app)


class TestActivities:
    """Tests for the /activities endpoint"""

    def test_get_activities(self):
        """Test fetching all activities"""
        response = client.get("/activities")
        assert response.status_code == 200
        
        activities = response.json()
        assert isinstance(activities, dict)
        assert len(activities) > 0
        assert "Chess Club" in activities
        assert "Programming Class" in activities

    def test_activities_have_required_fields(self):
        """Test that activities have all required fields"""
        response = client.get("/activities")
        activities = response.json()
        
        for activity_name, activity_details in activities.items():
            assert "description" in activity_details
            assert "schedule" in activity_details
            assert "max_participants" in activity_details
            assert "participants" in activity_details
            assert isinstance(activity_details["participants"], list)


class TestSignup:
    """Tests for signup functionality"""

    def test_signup_for_activity(self):
        """Test signing up for an activity"""
        email = "test@mergington.edu"
        activity = "Chess Club"
        
        response = client.post(
            f"/activities/{activity}/signup?email={email}"
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert email in data["message"]
        assert activity in data["message"]

    def test_signup_duplicate_email(self):
        """Test that duplicate signups are rejected"""
        email = "duplicate@mergington.edu"
        activity = "Programming Class"
        
        # First signup should succeed
        response1 = client.post(
            f"/activities/{activity}/signup?email={email}"
        )
        assert response1.status_code == 200
        
        # Second signup with same email should fail
        response2 = client.post(
            f"/activities/{activity}/signup?email={email}"
        )
        assert response2.status_code == 400
        data = response2.json()
        assert "already signed up" in data["detail"]

    def test_signup_activity_not_found(self):
        """Test signing up for non-existent activity"""
        response = client.post(
            "/activities/NonExistent/signup?email=test@mergington.edu"
        )
        assert response.status_code == 404
        data = response.json()
        assert "Activity not found" in data["detail"]

    def test_signup_activity_full(self):
        """Test signing up for a full activity"""
        activity = "Tennis Club"  # Has max_participants of 10
        
        # Get current participants count
        activities = client.get("/activities").json()
        current_count = len(activities[activity]["participants"])
        max_participants = activities[activity]["max_participants"]
        
        # Fill up the activity if not already full
        spots_available = max_participants - current_count
        
        if spots_available > 0:
            for i in range(spots_available):
                email = f"participant{i}@mergington.edu"
                response = client.post(
                    f"/activities/{activity}/signup?email={email}"
                )
                assert response.status_code == 200
        
        # Try to sign up when activity is full
        response = client.post(
            "/activities/{}/signup?email=overflow@mergington.edu".format(activity)
        )
        assert response.status_code == 400
        data = response.json()
        assert "full" in data["detail"]


class TestUnregister:
    """Tests for unregister functionality"""

    def test_unregister_from_activity(self):
        """Test unregistering from an activity"""
        email = "unregister@mergington.edu"
        activity = "Art Studio"
        
        # First, sign up
        signup_response = client.post(
            f"/activities/{activity}/signup?email={email}"
        )
        assert signup_response.status_code == 200
        
        # Then, unregister
        unregister_response = client.delete(
            f"/activities/{activity}/unregister?email={email}"
        )
        assert unregister_response.status_code == 200
        data = unregister_response.json()
        assert "Unregistered" in data["message"]
        assert email in data["message"]

    def test_unregister_not_registered(self):
        """Test unregistering when not registered"""
        email = "notregistered@mergington.edu"
        activity = "Music Band"
        
        response = client.delete(
            f"/activities/{activity}/unregister?email={email}"
        )
        assert response.status_code == 400
        data = response.json()
        assert "not registered" in data["detail"]

    def test_unregister_activity_not_found(self):
        """Test unregistering from non-existent activity"""
        response = client.delete(
            "/activities/NonExistent/unregister?email=test@mergington.edu"
        )
        assert response.status_code == 404
        data = response.json()
        assert "Activity not found" in data["detail"]


class TestIntegration:
    """Integration tests for the full flow"""

    def test_signup_and_unregister_flow(self):
        """Test the complete flow of signing up and unregistering"""
        email = "integration@mergington.edu"
        activity = "Debate Club"
        
        # Get initial participant count
        initial_response = client.get("/activities")
        initial_count = len(initial_response.json()[activity]["participants"])
        
        # Sign up
        signup_response = client.post(
            f"/activities/{activity}/signup?email={email}"
        )
        assert signup_response.status_code == 200
        
        # Verify participant was added
        after_signup = client.get("/activities")
        after_signup_count = len(after_signup.json()[activity]["participants"])
        assert after_signup_count == initial_count + 1
        
        # Unregister
        unregister_response = client.delete(
            f"/activities/{activity}/unregister?email={email}"
        )
        assert unregister_response.status_code == 200
        
        # Verify participant was removed
        after_unregister = client.get("/activities")
        after_unregister_count = len(after_unregister.json()[activity]["participants"])
        assert after_unregister_count == initial_count
