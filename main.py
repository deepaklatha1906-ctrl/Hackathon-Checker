import argparse
import sys
from app.scheduler.scheduler import run_pipeline, start_scheduler
from app.utils.logger import logger


def main():
    parser = argparse.ArgumentParser(
        description="Local Hackathon Discovery & Telegram Automation Bot"
    )
    parser.add_argument(
        "--run-now",
        action="store_true",
        help="Execute the pipeline immediately and exit."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run pipeline and print results without sending Telegram messages."
    )

    args = parser.parse_args()

    if args.dry_run or args.run_now:
        logger.info("⚡ EXECUTION ACTIVATED")
        run_pipeline(dry_run=args.dry_run)
        sys.exit(0)

    # Standard execution / scheduled daemon mode
    logger.info("⚡ Executing initial pipeline run...")
    run_pipeline(dry_run=False)
    logger.info("🚀 Starting Local Hackathon Scheduler Daemon Service...")
    start_scheduler()



if __name__ == "__main__":
    main()
