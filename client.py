import requests
import json
import logging
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DistributedKVClient:
    def __init__(self, node_urls: List[str]):
        """
        Initialize client with list of storage node URLs

        Args:
            node_urls: List of node URLs (e.g., ['http://localhost:5001', 'http://localhost:5002'])
        """
        self.node_urls = node_urls
        self.timeout = 5  # seconds

    def put(self, key: str, value: Any) -> Dict[str, Any]:
        """
        Write key-value pair to all storage nodes

        Args:
            key: Key to store
            value: Value to store

        Returns:
            Dictionary with write results
        """
        successful_nodes = []
        failed_nodes = []
        responses = []

        payload = {
            'key': key,
            'value': value
        }

        headers = {'Content-Type': 'application/json'}

        def write_to_node(node_url: str) -> tuple:
            """Helper function to write to a single node"""
            try:
                response = requests.put(
                    f"{node_url}/put",
                    json=payload,
                    headers=headers,
                    timeout=self.timeout
                )

                if response.status_code == 200:
                    return node_url, True, response.json()
                else:
                    return node_url, False, response.json()
            except requests.exceptions.RequestException as e:
                return node_url, False, {'error': str(e)}


        with ThreadPoolExecutor(max_workers=len(self.node_urls)) as executor:
            futures = {executor.submit(write_to_node, url): url for url in self.node_urls}

            for future in as_completed(futures):
                node_url, success, response_data = future.result()

                if success:
                    successful_nodes.append(node_url)
                else:
                    failed_nodes.append(node_url)

                responses.append({
                    'node_url': node_url,
                    'success': success,
                    'response': response_data
                })

        result = {
            'key': key,
            'value': value,
            'successful_nodes': successful_nodes,
            'failed_nodes': failed_nodes,
            'total_nodes': len(self.node_urls),
            'success_count': len(successful_nodes),
            'failure_count': len(failed_nodes),
            'responses': responses
        }

        logger.info(f"Write operation for key '{key}': {len(successful_nodes)}/{len(self.node_urls)} nodes successful")

        return result

    def get(self, key: str, preferred_node: Optional[str] = None) -> Dict[str, Any]:
        """
        Read value for a key from a storage node

        Args:
            key: Key to retrieve
            preferred_node: Optional specific node URL to read from

        Returns:
            Dictionary with read results
        """
        nodes_to_try = [preferred_node] if preferred_node else self.node_urls

        for node_url in nodes_to_try:
            try:
                response = requests.get(
                    f"{node_url}/get",
                    params={'key': key},
                    timeout=self.timeout
                )

                if response.status_code == 200:
                    data = response.json()
                    logger.info(f"Read operation for key '{key}' successful from {node_url}")

                    return {
                        'success': True,
                        'node_url': node_url,
                        'key': key,
                        'value': data.get('value'),
                        'response': data
                    }
                elif response.status_code == 404:
                    logger.info(f"Key '{key}' not found on {node_url}")
                    continue
                else:
                    logger.warning(f"Unexpected response from {node_url}: {response.status_code}")
                    continue

            except requests.exceptions.RequestException as e:
                logger.warning(f"Failed to read from {node_url}: {str(e)}")
                continue

        return {
            'success': False,
            'key': key,
            'error': f"Key '{key}' not found on any available node"
        }

    def health_check(self) -> Dict[str, Any]:
        """Check health of all nodes"""
        node_status = {}

        for node_url in self.node_urls:
            try:
                response = requests.get(f"{node_url}/health", timeout=self.timeout)
                node_status[node_url] = {
                    'healthy': response.status_code == 200,
                    'response': response.json() if response.status_code == 200 else None
                }
            except requests.exceptions.RequestException:
                node_status[node_url] = {
                    'healthy': False,
                    'response': None
                }

        return node_status


def main():
    """Simple example of how to use the client"""

    node_urls = [
        'http://localhost:5001',
        'http://localhost:5002',
        'http://localhost:5003'
    ]


    client = DistributedKVClient(node_urls)


    print("Distributed KV Client Example")
    print("-" * 30)


    print("\nChecking node health...")
    health = client.health_check()
    for url, status in health.items():
        print(f"  {url}: {'✓ Healthy' if status['healthy'] else '✗ Unhealthy'}")


    print("\nWriting data...")
    result = client.put("example_key", "example_value")
    print(f"  Write successful on {result['success_count']}/{result['total_nodes']} nodes")


    print("\nReading data...")
    read_result = client.get("example_key")
    if read_result['success']:
        print(f"  Value: {read_result['value']}")
    else:
        print(f"  Read failed: {read_result['error']}")


if __name__ == '__main__':
    main()