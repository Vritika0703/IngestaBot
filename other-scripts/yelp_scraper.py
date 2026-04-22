import requests
import boto3
import json
import time
from decimal import Decimal
from elasticsearch import Elasticsearch, RequestsHttpConnection
from requests_aws4auth import AWS4Auth

# --- CONFIGURATION ---
YELP_API_KEY = 'YOUR_YELP_API_KEY'  # Update this!
DDB_TABLE_NAME = 'yelp-restaurants'
ES_HOST = 'YOUR_ES_HOST' # e.g. search-restaurants-xyz.us-east-1.es.amazonaws.com
REGION = 'us-east-1'
CUISINES = ['japanese', 'italian', 'mexican', 'chinese', 'indian']

# --- AWS SETUP ---
dynamodb = boto3.resource('dynamodb', region_name=REGION)
table = dynamodb.Table(DDB_TABLE_NAME)

# Elasticsearch setup (using AWS4Auth for better security)
# Note: You may need to pip install requests-aws4auth elasticsearch
# credentials = boto3.Session().get_credentials()
# awsauth = AWS4Auth(credentials.access_key, credentials.secret_key, REGION, 'es', session_token=credentials.token)
# es = Elasticsearch(
#     hosts=[{'host': ES_HOST, 'port': 443}],
#     http_auth=awsauth,
#     use_ssl=True,
#     verify_certs=True,
#     connection_class=RequestsHttpConnection
# )

def fetch_restaurants(cuisine, limit=50, offset=0):
    url = f"https://api.yelp.com/v3/businesses/search?location=Manhattan&term={cuisine} restaurants&limit={limit}&offset={offset}"
    headers = {"Authorization": f"Bearer {YELP_API_KEY}"}
    response = requests.get(url, headers=headers)
    return response.json().get('businesses', [])

def scrape_and_store():
    count = 0
    for cuisine in CUISINES:
        print(f"Scraping {cuisine}...")
        cuisine_count = 0
        while cuisine_count < 200:
            businesses = fetch_restaurants(cuisine, limit=50, offset=cuisine_count)
            if not businesses:
                break
            
            for biz in businesses:
                item = {
                    'Business ID': biz['id'],
                    'name': biz['name'],
                    'address': ", ".join(biz['location']['display_address']),
                    'coordinates': json.loads(json.dumps(biz['coordinates']), parse_float=Decimal),
                    'review_count': biz['review_count'],
                    'rating': Decimal(str(biz['rating'])),
                    'zip_code': biz['location']['zip_code'],
                    'cuisine': cuisine,
                    'insertedAtTimestamp': str(int(time.time()))
                }
                
                # 1. Store in DynamoDB
                try:
                    table.put_item(Item=item)
                except Exception as e:
                    print(f"Failed to store {biz['id']} in DDB: {e}")

                # 2. Store in Elasticsearch (Partial Info)
                # es_item = {
                #     "RestaurantID": biz['id'],
                #     "cuisine": cuisine
                # }
                # try:
                #     es.index(index="restaurants", doc_type="Restaurant", id=biz['id'], body=es_item)
                # except Exception as e:
                #     print(f"Failed to index {biz['id']} in ES: {e}")
                
                cuisine_count += 1
                count += 1
            
            print(f" Progress: {count} restaurants indexed.")
            time.sleep(0.1) # Be nice to APIs

    print(f"Finished! Total restaurants: {count}")

if __name__ == "__main__":
    # scrape_and_store()
    print("Scraper ready. Update YELP_API_KEY and ES_HOST before running.")
