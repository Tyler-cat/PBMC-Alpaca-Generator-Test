#!/usr/bin/env python3
"""
架构依赖性诊断分析脚本
用于验证异步架构残留问题的根本原因
"""
import os
import re
from pathlib import Path
from typing import Dict, List, Tuple

class ArchitectureDiagnostic:
    def __init__(self):
        self.src_dir = Path("src")
        self.async_patterns = {
            'asyncio_import': r'import\s+asyncio|from\s+asyncio\s+import',
            'aiofiles_import': r'import\s+aiofiles|from\s+aiofiles\s+import',  
            'async_def': r'async\s+def\s+\w+',
            'await_call': r'await\s+\w+',
            'asyncio_usage': r'asyncio\.\w+',
            'aiofiles_usage': r'aiofiles\.\w+',
            'async_context': r'async\s+with',
        }
        
    def scan_file(self, file_path: Path) -> Dict[str, int]:
        """扫描单个文件的异步代码模式"""
        results = {pattern: 0 for pattern in self.async_patterns}
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            for pattern_name, pattern in self.async_patterns.items():
                matches = re.findall(pattern, content, re.MULTILINE)
                results[pattern_name] = len(matches)
                
        except Exception as e:
            print(f"❌ 扫描文件失败 {file_path}: {e}")
            
        return results
        
    def analyze_architecture_consistency(self) -> Dict[str, any]:
        """分析架构一致性"""
        analysis = {
            'files_analyzed': 0,
            'async_files': [],
            'sync_files': [],
            'mixed_files': [],
            'total_async_points': 0,
            'dependency_conflicts': [],
            'architecture_assessment': ''
        }
        
        print("🔍 开始架构一致性分析...")
        print("=" * 60)
        
        for py_file in self.src_dir.glob('*.py'):
            if py_file.name.startswith('__'):
                continue
                
            analysis['files_analyzed'] += 1
            results = self.scan_file(py_file)
            
            # 计算异步代码点总数
            async_points = sum(results.values())
            analysis['total_async_points'] += async_points
            
            # 分类文件类型
            has_async = any(results[key] > 0 for key in ['async_def', 'await_call', 'asyncio_usage'])
            has_sync_only = async_points == 0
            
            file_info = {
                'file': str(py_file),
                'async_points': async_points,
                'patterns': results
            }
            
            if has_sync_only:
                analysis['sync_files'].append(file_info)
                print(f"✅ 纯同步文件: {py_file.name}")
            elif has_async:
                # 检查是否为混合架构
                if results['aiofiles_import'] > 0 and results['async_def'] > 0:
                    analysis['mixed_files'].append(file_info)
                    print(f"⚠️  混合架构文件: {py_file.name} (异步点: {async_points})")
                else:
                    analysis['async_files'].append(file_info)
                    print(f"🔄 异步文件: {py_file.name} (异步点: {async_points})")
                    
                # 检查依赖冲突
                if results['aiofiles_import'] > 0:
                    analysis['dependency_conflicts'].append({
                        'file': str(py_file),
                        'issue': 'aiofiles导入但未在requirements.txt中'
                    })
        
        # 架构评估
        async_file_count = len(analysis['async_files']) + len(analysis['mixed_files'])
        sync_file_count = len(analysis['sync_files'])
        
        if async_file_count > sync_file_count:
            analysis['architecture_assessment'] = '系统主要基于异步架构设计'
        elif sync_file_count > async_file_count:
            analysis['architecture_assessment'] = '系统主要基于同步架构设计'
        else:
            analysis['architecture_assessment'] = '系统架构不一致，混合异步和同步设计'
            
        return analysis
        
    def validate_task34_migration(self) -> Dict[str, any]:
        """验证Task #34迁移的完整性"""
        print("\n🔍 验证Task #34同步架构迁移完整性...")
        print("=" * 60)
        
        migration_status = {
            'claimed_complete': True,  # Task #34声称完成迁移
            'actually_complete': False,
            'remaining_async_modules': [],
            'migration_scope_assessment': ''
        }
        
        # 检查关键模块的迁移状态
        critical_modules = ['main.py', 'task_manager.py', 'file_processor.py', 'output_manager.py']
        
        for module in critical_modules:
            module_path = self.src_dir / module
            if module_path.exists():
                results = self.scan_file(module_path)
                async_points = sum(results.values())
                
                if async_points > 0:
                    migration_status['remaining_async_modules'].append({
                        'module': module,
                        'async_points': async_points,
                        'patterns': results
                    })
                    print(f"❌ {module}: 迁移不完整 (剩余异步点: {async_points})")
                else:
                    print(f"✅ {module}: 迁移完整")
        
        # 评估迁移范围
        if len(migration_status['remaining_async_modules']) > 0:
            migration_status['actually_complete'] = False
            migration_status['migration_scope_assessment'] = f"迁移严重不完整，{len(migration_status['remaining_async_modules'])}个关键模块仍包含异步代码"
        else:
            migration_status['actually_complete'] = True
            migration_status['migration_scope_assessment'] = "迁移完整"
            
        return migration_status
        
    def generate_diagnosis_report(self):
        """生成完整诊断报告"""
        print("\n🏥 **架构依赖性诊断报告**")
        print("=" * 60)
        
        # 执行分析
        arch_analysis = self.analyze_architecture_consistency()
        migration_analysis = self.validate_task34_migration()
        
        print(f"\n📊 **架构分析结果**:")
        print(f"- 总文件数: {arch_analysis['files_analyzed']}")
        print(f"- 异步文件数: {len(arch_analysis['async_files'])}")
        print(f"- 混合架构文件数: {len(arch_analysis['mixed_files'])}")
        print(f"- 纯同步文件数: {len(arch_analysis['sync_files'])}")
        print(f"- 总异步代码点: {arch_analysis['total_async_points']}")
        print(f"- 架构评估: {arch_analysis['architecture_assessment']}")
        
        print(f"\n🔍 **Task #34迁移验证**:")
        print(f"- 声称完成: {migration_analysis['claimed_complete']}")
        print(f"- 实际完成: {migration_analysis['actually_complete']}")
        print(f"- 评估结果: {migration_analysis['migration_scope_assessment']}")
        
        print(f"\n⚠️  **依赖冲突**:")
        for conflict in arch_analysis['dependency_conflicts']:
            print(f"- {conflict['file']}: {conflict['issue']}")
            
        print(f"\n🎯 **诊断结论**:")
        if arch_analysis['total_async_points'] > 50:
            print("✅ 假设1验证：系统确实主要基于异步架构设计")
        
        if not migration_analysis['actually_complete']:
            print("✅ 假设2验证：Task #34的迁移确实严重不完整")
            
        print(f"\n💡 **推荐解决方案**:")
        if arch_analysis['total_async_points'] > 50:
            print("- 方案1：回滚到完整异步架构，添加aiofiles依赖")
            print("- 方案2：完成完整的同步架构迁移（大工程）")
        else:
            print("- 方案1：完成剩余模块的同步迁移")

if __name__ == "__main__":
    diagnostic = ArchitectureDiagnostic()
    diagnostic.generate_diagnosis_report()