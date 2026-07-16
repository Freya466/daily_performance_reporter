# main.py
from src.orchestrator.pipeline import ReportPipelineOrchestrator
from src.distribution.email_distributor import EmailDistributor
from src.config import get_distribution_config

if __name__ == "__main__":
    email_config = get_distribution_config()["email"]
    
    # Define our targeted executive recipient mailing list, repalce with real
    executives = email_config["recipients"]
    
    # Instantiate distribution driver component
    email_driver = EmailDistributor()
    
    # Bootstrap the pipeline engine passing the structural driver instance
    pipeline = ReportPipelineOrchestrator(distributor=email_driver)
    
    # Fire processing execution sequence
    pipeline.run_pipeline(recipient_list=executives)
