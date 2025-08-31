#!/bin/bash

# Test script to verify Docker setup is working correctly
# This script tests the basic functionality of the Docker setup

# Don't exit on error - we want to run all tests
set +e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}Llanero Docker Setup Test${NC}"
echo -e "${BLUE}================================${NC}"
echo ""

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to test a condition
test_condition() {
    local test_name="$1"
    local condition="$2"
    
    echo -n "Testing $test_name... "
    
    if eval "$condition"; then
        echo -e "${GREEN}✓ PASSED${NC}"
        return 0
    else
        echo -e "${RED}✗ FAILED${NC}"
        return 1
    fi
}

# Track test results
TESTS_PASSED=0
TESTS_FAILED=0

# Test 1: Check Docker installation
if test_condition "Docker installation" "command_exists docker"; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
    echo -e "${RED}   Please install Docker first${NC}"
fi

# Test 2: Check Docker Compose installation
if test_condition "Docker Compose installation" "command_exists docker-compose"; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
    echo -e "${RED}   Please install Docker Compose first${NC}"
fi

# Test 3: Check required files exist
if test_condition "Dockerfile exists" "[ -f Dockerfile ]"; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

if test_condition "docker-compose.yml exists" "[ -f docker-compose.yml ]"; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

if test_condition "docker-entrypoint.sh exists" "[ -f docker-entrypoint.sh ]"; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

if test_condition "docker-entrypoint.sh is executable" "[ -x docker-entrypoint.sh ]"; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

if test_condition "env.docker.example exists" "[ -f env.docker.example ]"; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

# Test 4: Check if .env file exists (warn if not)
if [ -f .env ]; then
    echo -e "${GREEN}✓ .env file exists${NC}"
else
    echo -e "${YELLOW}⚠ .env file not found - will be created from template${NC}"
fi

# Test 5: Try to build the Docker image
echo ""
echo -e "${BLUE}Building Docker image...${NC}"
if docker-compose build --no-cache > /tmp/docker-build.log 2>&1; then
    echo -e "${GREEN}✓ Docker image built successfully${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}✗ Docker image build failed${NC}"
    echo -e "${RED}   Check /tmp/docker-build.log for details${NC}"
    ((TESTS_FAILED++))
fi

# Test 6: Check if the image was created
if test_condition "Docker image created" "docker images | grep -q llanero"; then
    ((TESTS_PASSED++))
else
    ((TESTS_FAILED++))
fi

# Test 7: Test container startup (dry run)
echo ""
echo -e "${BLUE}Testing container configuration...${NC}"
if docker-compose config > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Docker Compose configuration is valid${NC}"
    ((TESTS_PASSED++))
else
    echo -e "${RED}✗ Docker Compose configuration is invalid${NC}"
    ((TESTS_FAILED++))
fi

# Summary
echo ""
echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}Test Summary${NC}"
echo -e "${BLUE}================================${NC}"
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"
echo ""

if [ $TESTS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed! Your Docker setup is ready.${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Copy env.docker.example to .env and configure it"
    echo "2. Run: ./docker-helper.sh start"
    echo "3. Open http://localhost:5000 in your browser"
    exit 0
else
    echo -e "${RED}✗ Some tests failed. Please fix the issues above.${NC}"
    exit 1
fi
