import setuptools

with open("README.md") as f:
    long_description = f.read()

setuptools.setup(
    name="network_vpc_cdk",
    version="1.0.0",
    description="AWS VPC Network CDK Stack",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Kiro AI",
    packages=setuptools.find_packages(exclude=["tests"]),
    install_requires=[
        "aws-cdk-lib==2.143.0",
        "constructs>=10.0.0,<11.0.0",
    ],
    python_requires=">=3.9",
)
