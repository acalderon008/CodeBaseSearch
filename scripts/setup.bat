@echo off
REM Setup script for Code Search Engine

echo 🚀 Setting up Intelligent Code Search Engine...

REM Check if Docker is installed
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker is not installed. Please install Docker first.
    exit /b 1
)

REM Check if Docker Compose is installed
docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker Compose is not installed. Please install Docker Compose first.
    exit /b 1
)

REM Create .env file if it doesn't exist
if not exist .env (
    echo 📝 Creating .env file from template...
    copy env.example .env
    echo ⚠️  Please edit .env file and add your OpenAI API key
    echo    OPENAI_API_KEY=your_openai_api_key_here
)

REM Create necessary directories
echo 📁 Creating necessary directories...
if not exist data mkdir data
if not exist logs mkdir logs

REM Build and start services
echo 🔨 Building and starting services...
docker-compose up -d --build

REM Wait for services to be ready
echo ⏳ Waiting for services to be ready...
timeout /t 10 /nobreak >nul

REM Check if services are running
echo 🔍 Checking service status...
docker-compose ps

echo.
echo ✅ Setup complete!
echo.
echo 🌐 Access the application:
echo    Frontend: http://localhost:3000
echo    API Docs: http://localhost:8000/docs
echo    Health:   http://localhost:8000/health
echo.
echo 📚 Next steps:
echo    1. Add your OpenAI API key to .env file
echo    2. Restart services: docker-compose restart
echo    3. Add a repository in the web interface
echo    4. Start searching your code!
echo.
echo 🛠️  Useful commands:
echo    View logs:    docker-compose logs -f
echo    Stop:         docker-compose down
echo    Restart:      docker-compose restart
echo    Update:       docker-compose pull ^&^& docker-compose up -d
