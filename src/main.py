# main.py
# starts the scheduler engine to run the pipeline automatically at a specified time each day

# from src.orchestrator.pipeline import ReportPipelineOrchestrator
from src.orchestrator.scheduler import ReportScheduler
# from src.distribution.email_distributor import EmailDistributor
from src.config import get_distribution_config

if __name__ == "__main__":
    email_config = get_distribution_config()["email"]
    executives = email_config["recipients"]

    print("Welcome to Daily Product Summary Reporter!")
    print("Select your preferred mode of operation:")
    print("[1] Internal scheduler")
    print("[2] Manual execution")

    choice = input("Enter your choice (1 or 2): ")

    if choice == "1":
        print("[Main] Starting the internal scheduler engine for daily report distribution...")
        #internal scheduler, option 1
        runtime = email_config["run_time"]
    else:
        print("[Main] Initiating manual report execution...")
        # No internal scheduler, option 2
        runtime = None

    print("To quit, enter Ctrl+C or close the terminal window.")

    scheduler = ReportScheduler(recipient_list=executives)
    
    scheduler.start(run_time=runtime)

