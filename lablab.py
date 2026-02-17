from client import DistributedKVClient
import time


def main():
    node_urls = [
        'http://localhost:5001',
        'http://localhost:5002',
        'http://localhost:5003'
    ]

    print("=== Distributed KV Store Client ===")
    print(f"Connecting to {len(node_urls)} nodes: {node_urls}")


    client = DistributedKVClient(node_urls)


    print("\n1. Checking node health...")
    health = client.health_check()

    all_healthy = True
    for url, status in health.items():
        if status['healthy']:
            print(f"   ✓ {url} - Healthy")
        else:
            print(f"   ✗ {url} - NOT RESPONDING")
            all_healthy = False

    if not all_healthy:
        print("\n⚠️  Warning: Some nodes are not running!")
        print("   Make sure to start storage nodes first:")
        print("   python storage_node.py --port 5001 --node-id node1")
        print("   python storage_node.py --port 5002 --node-id node2")
        print("   python storage_node.py --port 5003 --node-id node3")
        return

    # Interactive menu
    while True:
        print("\n" + "=" * 50)
        print("COMMANDS:")
        print("  1. Write data (put)")
        print("  2. Read data (get)")
        print("  3. Check health")
        print("  4. Exit")
        print("=" * 50)

        choice = input("\nEnter choice (1-4): ").strip()

        if choice == '1':

            key = input("Enter key: ").strip()
            value = input("Enter value: ").strip()

            if key and value:
                print(f"\nWriting '{key}' = '{value}' to all nodes...")
                result = client.put(key, value)

                print(f"\n✓ Write completed!")
                print(f"  Successful nodes: {result['successful_nodes']}")
                print(f"  Failed nodes: {result['failed_nodes']}")
                print(f"  Success rate: {result['success_count']}/{result['total_nodes']}")
            else:
                print("Key and value cannot be empty!")

        elif choice == '2':

            key = input("Enter key to read: ").strip()

            if key:
                print(f"\nReading '{key}' from nodes...")


                for node_url in node_urls:
                    result = client.get(key, preferred_node=node_url)

                    if result['success']:
                        print(f"  ✓ {node_url}: {result['value']}")
                    else:
                        print(f"  ✗ {node_url}: Key not found")
            else:
                print("❌ Key cannot be empty!")

        elif choice == '3':

            print("\nChecking node health...")
            health = client.health_check()

            for url, status in health.items():
                if status['healthy']:
                    node_info = status.get('response', {})
                    print(f"  ✓ {url} - Healthy (Node: {node_info.get('node_id', 'unknown')})")
                else:
                    print(f"  ✗ {url} - Unhealthy")

        elif choice == '4':
            print("\nGoodbye!")
            break

        else:
            print("❌ Invalid choice. Please enter 1-4.")

        time.sleep(1)


if __name__ == "__main__":
    main()