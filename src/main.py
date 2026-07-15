# main.py
from src.orchestrator.pipeline import ReportPipelineOrchestrator
from src.distribution.email_distributor import EmailDistributor

if __name__ == "__main__":
    # Define our targeted executive recipient mailing list, repalce with real
    executives = ["ceo@yourcompany.com", "cfo@yourcompany.com"]
    
    # Instantiate distribution driver component
    email_driver = EmailDistributor()
    
    # Bootstrap the pipeline engine passing the structural driver instance
    pipeline = ReportPipelineOrchestrator(distributor=email_driver)
    
    # Fire processing execution sequence
    pipeline.run_pipeline(recipient_list=executives)
