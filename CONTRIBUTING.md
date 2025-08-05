# Contributing to iCloud Doctor

Thank you for your interest in contributing to iCloud Doctor! This document provides guidelines for contributing to the project.

## 🚀 Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally
3. **Create a feature branch** for your changes
4. **Make your changes** following the guidelines below
5. **Test your changes** thoroughly
6. **Submit a pull request**

## 📋 Development Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up pre-commit hooks** (optional):
   ```bash
   pip install pre-commit
   pre-commit install
   ```

3. **Run tests** (when available):
   ```bash
   python -m pytest tests/
   ```

## 🎯 Contribution Guidelines

### Code Style

- Follow PEP 8 style guidelines
- Use meaningful variable and function names
- Add docstrings to all functions and classes
- Keep functions focused and single-purpose

### Commit Messages

Use conventional commit format:
```
type(scope): description

[optional body]

[optional footer]
```

Examples:
- `feat(migration): add batch download functionality`
- `fix(progress): resolve timeout issues in download`
- `docs(readme): update installation instructions`

### Pull Request Process

1. **Update documentation** if needed
2. **Add tests** for new functionality
3. **Update requirements.txt** if adding dependencies
4. **Test on macOS** (required for iCloud functionality)
5. **Provide clear description** of changes

## 🐛 Bug Reports

When reporting bugs, please include:

1. **Operating system** and version
2. **Python version**
3. **Steps to reproduce**
4. **Expected vs actual behavior**
5. **Log files** (if available)
6. **Configuration** (with sensitive data removed)

## 💡 Feature Requests

For feature requests, please:

1. **Describe the feature** clearly
2. **Explain the use case**
3. **Consider alternatives** that might already exist
4. **Provide examples** if possible

## 🧪 Testing

### Manual Testing Checklist

- [ ] Test on macOS with iCloud Drive
- [ ] Verify file metadata preservation
- [ ] Test with different file types
- [ ] Check error handling
- [ ] Verify progress monitoring
- [ ] Test backup and rollback functionality

### Testing Scenarios

1. **Small file migration** (text files)
2. **Large file migration** (videos, images)
3. **Mixed file types**
4. **Error conditions** (insufficient space, permissions)
5. **Dry run mode**
6. **Rollback functionality**

## 📝 Documentation

When contributing documentation:

1. **Update README.md** for user-facing changes
2. **Add inline comments** for complex code
3. **Update docstrings** for new functions
4. **Include examples** in documentation

## 🔒 Security

- **Never commit sensitive data** (API keys, passwords)
- **Use environment variables** for configuration
- **Sanitize log output** before sharing
- **Test with dummy data** when possible

## 🏷️ Versioning

We use [Semantic Versioning](https://semver.org/):

- **MAJOR**: Incompatible API changes
- **MINOR**: New functionality (backward compatible)
- **PATCH**: Bug fixes (backward compatible)

## 📞 Getting Help

- **GitHub Issues**: For bugs and feature requests
- **GitHub Discussions**: For questions and ideas
- **Code Review**: For feedback on pull requests

## 🙏 Recognition

Contributors will be recognized in:
- **README.md** contributors section
- **GitHub contributors** page
- **Release notes** for significant contributions

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to iCloud Doctor! 🎉 