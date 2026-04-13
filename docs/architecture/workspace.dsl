workspace "Example ML Platform" "Living Architecture — Layer-to-Service Block Diagram" {

    model {
        # ==========================================
        # EXTERNAL ACTORS (Two User Types)
        # ==========================================
        platformOperator = person "Platform operator" "Manages discovery, ingestion, and retrieval on the ML platform" "External,Public"
        knowledgeConsumer = person "Knowledge consumer" "Customer, engineer, or application that consumes ML-powered answers" "External,Public"

        # ==========================================
        # INPUT SOURCES (What the platform consumes)
        # ==========================================
        publicWeb = softwareSystem "Public web (example.com)" "Public web content from example.com" "ExternalSystem,Public"
        contentPlatformSys = softwareSystem "ContentPlatform" "Technical articles and guides (content platform)" "ExternalSystem,Public"
        fileSource = softwareSystem "Files" "Uploaded documents (PDF, DOCX, HTML)" "ExternalSystem,Public"
        structuredData = softwareSystem "Structured Data" "JSON and structured data feeds" "ExternalSystem,Public"

        # ==========================================
        # CONSUMPTION CHANNELS (Who consumes the platform)
        # ==========================================
        cxAssistant = softwareSystem "CX Assistant" "Customer experience AI assistant" "ExternalSystem,Public"
        internalAssistant = softwareSystem "Internal Assistant" "Internal knowledge assistant" "ExternalSystem,Public"
        virtualAssistant = softwareSystem "Virtual Assistant" "Conversational AI interface" "ExternalSystem,Public"
        chatPlatformAgent = softwareSystem "ChatPlatform Agent" "ChatPlatform-integrated AI agent" "ExternalSystem,Public"
        sherlock = softwareSystem "Diagnostics" "Automated troubleshooting and diagnostics" "ExternalSystem,Public"

        # ==========================================
        # EXAMPLE ML PLATFORM (The Platform)
        # ==========================================
        mlPlatform = softwareSystem "Example ML Platform" "AI-driven knowledge platform with Control Plane / Data Plane architecture" {

            !docs documentation
            !adrs decisions

            # --- Control Plane ---
            group "Control Plane" {
                cc = container "CC (Control Center)" "Identity, orchestration, URL management, and routing" "FastAPI" "ControlPlane,Public"
                ccBackend = container "CC Backend" "Backend orchestration logic and event programming" "Python" "ControlPlane,Internal"
                discoveryApi = container "Discovery (REST API)" "Discovers URLs and sub-URLs for a given site" "FastAPI" "ControlPlane,Internal"
            }

            # --- Signaling Layer (between Control Plane and Data Plane) ---
            group "Signaling Layer" {
                changeDetectionEventQueue = container "Change Detection (Event/Queue)" "Monitors URLs for content changes, emits reingestion requests" "Python" "Service,Internal"
                mongoChangeStream = container "Mongo Change Stream / Queue" "Stores and routes event intents between Control Plane and workers" "MongoDB Change Streams" "EventBus,Internal"
                changeDetectionWorker = container "Change Detection Worker" "Processes change stream events, executes re-detection jobs" "Python Worker" "Service,Internal"
            }

            # --- Data Plane ---
            group "Data Plane" {
                ingest = container "Ingest" "Executes heavy data ingestion pipelines, writes to graph store" "Python Worker" "DataPlane,Internal"
                retrieval = container "Retrieval" "Fetches embedded context from graph store for consumer queries" "Python Worker" "DataPlane,Public"
            }

            # --- Data Stores ---
            group "Data Stores" {
                mongo = container "Mongo" "Document store for discovered URLs and platform metadata" "MongoDB" "Database,Internal"
                neo4jDb = container "Neo4j DB" "Graph database for ingested knowledge and retrieval context" "Neo4j" "Database,Internal"
            }
        }

        # ==========================================
        # RELATIONSHIPS (The Physics of the System)
        # ==========================================

        # --- L1: Platform operator -> Platform (left side) ---
        platformOperator -> mlPlatform "Manages platform configuration and data pipelines" "HTTPS"

        # --- L1: Platform -> Knowledge consumer (right side) ---
        mlPlatform -> knowledgeConsumer "Delivers AI-powered knowledge and answers" "HTTPS/REST"

        # --- L1: Input Sources -> Platform ---
        publicWeb -> mlPlatform "Supplies web content for ingestion" "HTTPS/Crawl"
        contentPlatformSys -> mlPlatform "Supplies technical articles for ingestion" "HTTPS/API"
        fileSource -> mlPlatform "Provides documents for ingestion" "Upload"
        structuredData -> mlPlatform "Provides structured data feeds" "API/Batch"

        # --- L1: Platform -> Consumption Channels ---
        mlPlatform -> cxAssistant "Serves retrieved knowledge and context" "HTTPS/REST"
        mlPlatform -> internalAssistant "Serves retrieved knowledge and context" "HTTPS/REST"
        mlPlatform -> virtualAssistant "Serves retrieved knowledge and context" "HTTPS/REST"
        mlPlatform -> chatPlatformAgent "Serves retrieved knowledge and context" "HTTPS/REST"
        mlPlatform -> sherlock "Serves diagnostic context and knowledge" "HTTPS/REST"

        # --- L1: Consumer -> Consumption Channels ---
        knowledgeConsumer -> cxAssistant "Asks questions, gets AI-powered answers" "HTTPS"
        knowledgeConsumer -> internalAssistant "Asks questions, gets AI-powered answers" "HTTPS"
        knowledgeConsumer -> virtualAssistant "Asks questions, gets AI-powered answers" "HTTPS"
        knowledgeConsumer -> chatPlatformAgent "Asks questions, gets AI-powered answers" "HTTPS"
        knowledgeConsumer -> sherlock "Gets automated diagnostics" "HTTPS"

        # --- L2: Platform operator -> Control Center UI ---
        platformOperator -> cc "Manages platform via UI" "HTTPS"

        # Control Plane Internal
        cc -> ccBackend "Dispatches orchestration commands" "Internal/RPC"
        cc -> mongo "Stores discovered URLs" "HTTPS/REST"
        cc -> discoveryApi "Submits URL and sub-URLs for discovery" "HTTPS/REST"
        discoveryApi -> cc "Returns discovered URLs" "HTTPS/REST"
        cc -> changeDetectionEventQueue "Submits URL for change monitoring" "HTTPS/REST"
        changeDetectionEventQueue -> cc "Notifies change detected, requests reingestion" "HTTPS/REST"

        # Control Plane Programming the Data Plane
        ccBackend -> ingest "Commands ingestion execution" "HTTPS/REST"
        ccBackend -> retrieval "Commands retrieval queries" "HTTPS/REST"

        # Signaling Flow
        ccBackend -> mongoChangeStream "Programs event routing rules" "MongoDB Driver"
        mongoChangeStream -> changeDetectionWorker "Routes change events to worker" "Change Stream Sub"

        # Data Plane to Data Stores
        ingest -> neo4jDb "Writes ingested data to graph" "Bolt/Cypher"
        retrieval -> neo4jDb "Reads graph context for queries" "Bolt/Cypher"
    }

    views {
        # L1 — System Context (All audiences): Sources -> Platform -> Channels + Consumers
        systemContext mlPlatform "L1_ML_Platform_Context" "System context: input sources, ML platform, consumption channels, and users" {
            include *
            autoLayout lr 400 250
        }

        # L2 — Public (filtered: no Internal or IP elements)
        container mlPlatform "L2_ML_Platform_Architecture_Public" "Architecture view for stakeholders — public-facing services only" {
            include *
            exclude element.tag==Internal
            exclude element.tag==IP
            autoLayout tb 400 250
        }

        # L2 — Internal (full topology with all 4 layer groups)
        container mlPlatform "L2_ML_Platform_Architecture_Internal" "Full architecture view — all services, signaling, and data stores" {
            include *
            autoLayout tb 400 250
        }

        theme https://static.structurizr.com/themes/default/theme.json

        styles {
            element "ControlPlane" {
                background #1168bd
                color #ffffff
                shape RoundedBox
            }
            element "DataPlane" {
                background #999999
                color #ffffff
                shape RoundedBox
            }
            element "EventBus" {
                background #f28022
                color #ffffff
                shape Pipe
            }
            element "Service" {
                background #438dd5
                color #ffffff
                shape RoundedBox
            }
            element "External" {
                background #08427b
                color #ffffff
                shape Person
            }
            element "ExternalSystem" {
                background #999999
                color #ffffff
                shape RoundedBox
            }
            element "Database" {
                background #438dd5
                color #ffffff
                shape Cylinder
            }
        }
    }

    configuration {
        scope softwaresystem
    }
}
