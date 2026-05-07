import requests
import json
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

def create_profile_via_zapply(data):
  # ==============================
  # Send data:
  # =============================
  profile_data = data['profile']
  send_data = {
    'key': settings.ZAPPLY_CRM_API_KEY,
    'address': profile_data.get('address', ''),
    'city': profile_data.get('city', ''),
    # 'state': profile_data.get('state', ''),
    'handicap': profile_data.get('handicap', ''),
    'phone': profile_data.get('phone', ''),
    'country': profile_data.get('country_id', '').name if profile_data.get('country_id', None) else "",
    'first_name': data['first_name'],
    'last_name': data['last_name'],
    'email': data['email'],
    'postcode': profile_data.get('post_code', ''),
    'gender':  "0",
    # 'birthday':  str(profile_data.get('birthday', '')),
  }
  if profile_data and profile_data.get('gender', False) == True:
      send_data['gender'] =  "1"
  jsonData = json.dumps(send_data)
  print('create_profile jsonData', jsonData)
  url = settings.ZAPPLY_CRM_API_ENDPOINT + 'post_lead_json/'
  r = requests.post(url, data=jsonData)
  return r.json()



def update_profile_via_zapply(data, token):
  profile_data = data['profile']
  send_data = {
    'id': token,
    'key': settings.ZAPPLY_CRM_API_KEY,
    'address': profile_data.get('address', ''),
    'city': profile_data.get('city', ''),
    # 'state': profile_data.get('state', ''),
    'handicap': profile_data.get('handicap', ''),
    'phone': profile_data.get('phone', ''),
    'country': profile_data.get('country_id', '').name if profile_data.get('country_id', None) else "",
    'first_name': data['first_name'],
    'last_name': data['last_name'],
    'email': data['email'],
    'postcode': profile_data.get('post_code', ''),
    'gender':  "0",
    # 'birthday':  str(profile_data.get('birthday', '')),
  }
  if profile_data and profile_data.get('gender', False) == True:
      send_data['gender'] =  "1"
  jsonData = json.dumps(send_data)
  print('update_profile jsonData', jsonData)
  url = settings.ZAPPLY_CRM_API_ENDPOINT + 'update_lead_json/'
  r = requests.post(url, data=jsonData)
  return r.json()

def get_zappli_profile(token):
  send_data = {
    'key': settings.ZAPPLY_CRM_API_KEY,
    'id': token,
  }
  jsonData = json.dumps(send_data)
  print('get_lead_json jsonData', jsonData)
  url = settings.ZAPPLY_CRM_API_ENDPOINT + 'get_lead_json/'
  r = requests.post(url, data=jsonData)
  return r.json()

def send_email_via_zapply(data, url_name = 'send_email'):
  # the format is {'key':'J0IUFr6HX4DpHU9JG8M6QIueTVzXjJZy', 'token' : '<lead token>', 'template': "<email template name>" ... }
  send_data = data
  send_data['key'] = settings.ZAPPLY_CRM_API_KEY
  jsonData = json.dumps(send_data)
  logger.info('send_email jsonData: {0}'.format(jsonData))
  print('send_email jsonData', jsonData)
  url = settings.ZAPPLY_CRM_API_ENDPOINT + url_name + '/'
  print(url)
  r = requests.post(url, data=jsonData)
  logger.info('response: {0}'.format(r))
  return r.json()

def find_leads_by_email_json(email):
  send_data = {
    'key': settings.ZAPPLY_CRM_API_KEY,
    'email': email,
  }
  jsonData = json.dumps(send_data)
  print('find_leads_by_email_json jsonData', jsonData)
  url = settings.ZAPPLY_CRM_API_ENDPOINT + 'find_leads_by_email_json/'
  r = requests.post(url, data=jsonData)
  return r.json()

