import logging
from acquirer.adapters.youtube import YouTubeAdapter
from acquirer.cascade import cascade_acquire

# Configure logging to see messages
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
    handlers=[
        logging.StreamHandler(),  # Console output
        logging.FileHandler('acquirer.log')  # Also save to file
    ]
)

def main():
    adapter = YouTubeAdapter()
    result = cascade_acquire(
        adapter=adapter,
        location="https://www.youtube.com/watch?v=tUMC3VmRXmo",
        storage_path="./downloads/"
    )
    print(result)
    if result.status == "acquired":
        print(f"Acquired {result.content_type_acquired}")
        print(f"Path: {result.file_path}")


if __name__== "__main__":
    # Example usage
    main()