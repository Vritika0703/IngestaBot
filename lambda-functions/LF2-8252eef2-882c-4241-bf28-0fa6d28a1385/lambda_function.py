import os, json, boto3, random, logging
import requests
from botocore.exceptions import ClientError
from requests.auth import HTTPBasicAuth

logger = logging.getLogger()
logger.setLevel(logging.INFO)

REGION = os.environ.get("REGION", "us-east-1")
SQS_URL = os.environ.get("SQS_URL")
DDB_TABLE = os.environ.get("DDB_TABLE")
SES_SENDER = os.environ.get("SES_SENDER")
ES_HOST = os.environ.get("ES_HOST") # Example: search-restaurants-xyz.us-east-1.es.amazonaws.com
ES_USER = os.environ.get("ES_USER")
ES_PASS = os.environ.get("ES_PASS")

sqs = boto3.client("sqs", region_name=REGION)
ddb = boto3.resource("dynamodb", region_name=REGION).Table(DDB_TABLE)
ses = boto3.client("ses", region_name=REGION)

def get_restaurant_ids_from_es(cuisine):
    """Query Elasticsearch for restaurant IDs matching the cuisine."""
    url = f"https://{ES_HOST}/restaurants/_search"
    query = {
        "size": 50,
        "query": {
            "match": {"cuisine": cuisine}
        }
    }
    try:
        # Using basic auth if credentials provided, else simple request
        auth = HTTPBasicAuth(ES_USER, ES_PASS) if ES_USER else None
        headers = {"Content-Type": "application/json"}
        resp = requests.get(url, auth=auth, headers=headers, data=json.dumps(query), timeout=5)
        resp.raise_for_status()
        hits = resp.json().get("hits", {}).get("hits", [])
        return [h["_source"]["RestaurantID"] for h in hits]
    except Exception as e:
        logger.error("Elasticsearch query failed: %s", e)
        return []

def get_restaurant_details_from_ddb(restaurant_ids, limit=3):
    """Fetch metadata from DynamoDB for specific IDs."""
    if not restaurant_ids:
        return []
    
    random.shuffle(restaurant_ids)
    selected_ids = restaurant_ids[:limit]
    results = []
    
    for rid in selected_ids:
        try:
            resp = ddb.get_item(Key={"Business ID": rid}) # Based on common Yelp scraper keys
            if "Item" in resp:
                results.append(resp["Item"])
        except Exception as e:
            logger.error("DDB lookup failed for %s: %s", rid, e)
            
    return results

def compose_email_html(rests, cuisine, location):
    html = f"<h3>{len(rests)} {cuisine.title()} suggestions in {location.title()}</h3><ul>"
    for r in rests:
        name = r.get('name') or r.get('Name') or 'Unknown'
        address = r.get('address') or r.get('Address') or 'No address'
        html += f"<li><b>{name}</b><br/>{address}</li><br/>"
    html += "</ul><p>Enjoy your meal!</p>"
    return html

def send_email(recipient, subject, html_body, context):
    try:
        ses.send_email(
            Source=SES_SENDER,
            Destination={"ToAddresses": [recipient]},
            Message={
                "Subject": {"Data": subject},
                "Body": {"Html": {"Data": html_body}}
            }
        )
        logger.info("SES send success to %s", recipient)
        return True
    except ClientError as e:
        # Requirement: Log failure with requestId and error reason (Extra Credit C)
        request_id = context.aws_request_id
        error_code = e.response['Error']['Code']
        error_msg = e.response['Error']['Message']
        logger.error("SES send failed. RequestID: %s | Reason: %s | Message: %s", 
                     request_id, error_code, error_msg)
        return False

def lambda_handler(event, context):
    try:
        resp = sqs.receive_message(QueueUrl=SQS_URL, MaxNumberOfMessages=5, WaitTimeSeconds=0)
    except ClientError:
        logger.exception("SQS receive failed")
        return {"status": "error"}

    messages = resp.get("Messages", [])
    if not messages:
        logger.info("No messages to process.")
        return {"status": "empty"}

    deleted = 0
    for m in messages:
        body = json.loads(m["Body"])
        cuisine = body.get("cuisine", "food")
        location = body.get("location", "your area")
        email = body.get("email")
        
        # 1. Get IDs from OpenSearch (Elasticsearch)
        ids = get_restaurant_ids_from_es(cuisine)
        
        # 2. Get Details from DynamoDB
        restaurants = get_restaurant_details_from_ddb(ids, 3)
        
        if restaurants:
            html = compose_email_html(restaurants, cuisine, location)
            ok = send_email(email, f"{cuisine.title()} Picks for {location.title()}", html, context)
            if ok:
                sqs.delete_message(QueueUrl=SQS_URL, ReceiptHandle=m["ReceiptHandle"])
                deleted += 1
        else:
            logger.warning("No restaurants found for cuisine: %s", cuisine)
            # Optionally delete or keep in queue based on policy

    return {"status": "processed", "deleted": deleted}

