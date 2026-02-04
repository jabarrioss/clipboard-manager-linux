#!/usr/bin/env python3
"""
Setup script for Clipboard Manager.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / 'README.md'
if readme_file.exists():
    long_description = readme_file.read_text(encoding='utf-8')
else:
    long_description = "Encrypted clipboard history manager for Linux"

# Read requirements
requirements_file = Path(__file__).parent / 'requirements.txt'
if requirements_file.exists():
    requirements = requirements_file.read_text().splitlines()
    requirements = [r.strip() for r in requirements if r.strip() and not r.startswith('#')]
else:
    requirements = [
        'PyQt5>=5.15.0',
        'pysqlcipher3>=1.0.0',
        'python-xlib>=0.31',
        'keyring>=23.0.0',
        'secretstorage>=3.3.0',
        'Pillow>=9.0.0',
        'cryptography>=3.4.0',
    ]

setup(
    name='clipboard-manager',
    version='1.0.0',
    description='Encrypted clipboard history manager for Linux',
    long_description=long_description,
    long_description_content_type='text/markdown',
    author='Your Name',
    author_email='your.email@example.com',
    url='https://github.com/yourusername/clipboard-manager',
    license='MIT',
    
    packages=find_packages('src'),
    package_dir={'': 'src'},
    
    install_requires=requirements,
    
    python_requires='>=3.8',
    
    entry_points={
        'console_scripts': [
            'clipboardmanager=clipboardmanager.daemon:main',
        ],
    },
    
    data_files=[
        ('share/icons/hicolor/16x16/apps', [
            'resources/icons/hicolor/16x16/apps/clipboard-manager.svg'
        ]),
        ('share/icons/hicolor/22x22/apps', [
            'resources/icons/hicolor/22x22/apps/clipboard-manager.svg'
        ]),
        ('share/icons/hicolor/24x24/apps', [
            'resources/icons/hicolor/24x24/apps/clipboard-manager.svg'
        ]),
        ('share/icons/hicolor/scalable/apps', [
            'resources/icons/hicolor/scalable/apps/clipboard-manager.svg'
        ]),
        ('share/applications', ['clipboardmanager.desktop']),
    ],
    
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: End Users/Desktop',
        'License :: OSI Approved :: MIT License',
        'Operating System :: POSIX :: Linux',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Topic :: Desktop Environment',
        'Topic :: Utilities',
    ],
    
    keywords='clipboard manager history encryption linux',
    
    project_urls={
        'Bug Reports': 'https://github.com/yourusername/clipboard-manager/issues',
        'Source': 'https://github.com/yourusername/clipboard-manager',
    },
)
