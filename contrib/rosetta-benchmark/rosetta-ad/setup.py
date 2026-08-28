from setuptools import setup


setup(
    name="rosetta-ad",
    version="0.1.0",
    description="Bounded forward-mode AD for Flex ddG score-table calibration",
    packages=["rosetta_ad"],
    install_requires=["numpy>=1.13"],
)

