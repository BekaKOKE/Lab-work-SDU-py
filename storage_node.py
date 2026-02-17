from flask import Flask, request, jsonify
import argparse
import logging
from typing import Dict, Any

app = Flask(__name__)

# In-memory storage
storage: Dict[str, Any] = {}
node_id = None
port = None


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@app.route('/put', methods=['PUT'])
def put_handler():
    """Store a key-value pair locally"""
    try:
        data = request.get_json()

        if not data or 'key' not in data or 'value' not in data:
            return jsonify({
                'error': 'Missing key or value in request body',
                'status': 'error'
            }), 400

        key = data['key']
        value = data['value']

        # Store the value
        storage[key] = value

        logger.info(f"Node {node_id}: Stored key={key}, value={value}")

        return jsonify({
            'status': 'success',
            'node_id': node_id,
            'key': key,
            'value': value,
            'message': f'Key-value pair stored successfully on node {node_id}'
        }), 200

    except Exception as e:
        logger.error(f"Error in put_handler: {str(e)}")
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500


@app.route('/get', methods=['GET'])
def get_handler():
    """Retrieve value for a given key"""
    try:
        key = request.args.get('key')

        if not key:
            return jsonify({
                'error': 'Missing key parameter',
                'status': 'error'
            }), 400

        value = storage.get(key)

        if value is None:
            logger.info(f"Node {node_id}: Key {key} not found")
            return jsonify({
                'status': 'not_found',
                'node_id': node_id,
                'key': key,
                'message': f'Key {key} not found on node {node_id}'
            }), 404

        logger.info(f"Node {node_id}: Retrieved key={key}, value={value}")

        return jsonify({
            'status': 'success',
            'node_id': node_id,
            'key': key,
            'value': value
        }), 200

    except Exception as e:
        logger.error(f"Error in get_handler: {str(e)}")
        return jsonify({
            'error': str(e),
            'status': 'error'
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'node_id': node_id,
        'port': port,
        'storage_size': len(storage)
    }), 200


@app.route('/stats', methods=['GET'])
def stats():
    """Get node statistics"""
    return jsonify({
        'node_id': node_id,
        'port': port,
        'storage_size': len(storage),
        'keys': list(storage.keys())
    }), 200


def main():
    global node_id, port

    parser = argparse.ArgumentParser(description='Distributed KV Storage Node')
    parser.add_argument('--port', type=int, required=True, help='Port to run the node on')
    parser.add_argument('--node-id', type=str, required=True, help='Unique identifier for this node')

    args = parser.parse_args()

    node_id = args.node_id
    port = args.port

    logger.info(f"Starting storage node {node_id} on port {port}")

    app.run(host='0.0.0.0', port=port, debug=False)


if __name__ == '__main__':
    main()