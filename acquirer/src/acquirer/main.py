import logging

from acquirer.composition_root import run_acquire_source
from acquirer.logging import BoundaryLoggingAspect

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(name)s | %(levelname)s | %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('acquirer.log'),
    ],
)


@BoundaryLoggingAspect
def main() -> None:
    result = run_acquire_source()
    print(result)


if __name__ == "__main__":
    main()