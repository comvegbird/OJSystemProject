"""Run with Get-Content judge-worker/test_languages.py | docker compose exec -T judge-worker python -"""
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import docker
from worker import execute_case, source_name


class LanguageSandboxTest(unittest.TestCase):
    def test_concurrent_java(self):
        # Each JVM must have its own thread budget, even when every sandbox uses UID 65534.
        def run_one(_):
            with closing(docker.from_env()) as client:
                code = 'public class Main {public static void main(String[] a){System.out.println(7);}}'
                case = {'input': '', 'expectedOutput': '7'}
                return execute_case(client, code, case, 2000, 262144, language='java')['status']

        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(list(pool.map(run_one, range(4))), ['AC'] * 4)

    def test_judge(self):
        programs = {
            'python': 'print(sum(map(int,input().split())))',
            'c': '#include <stdio.h>\nint main(){int a,b;scanf("%d%d",&a,&b);printf("%d",a+b);}',
            'cpp': '#include <iostream>\nint main(){int a,b;std::cin>>a>>b;std::cout<<a+b;}',
            'java': '''import java.util.Scanner;
public final class Sum {
    public static void main(String[] args) {
        Scanner s = new Scanner(System.in);
        System.out.println(s.nextInt() + s.nextInt());
    }
}'''
        }
        self.assertEqual(source_name('java', programs['java']), 'Sum.java')
        with closing(docker.from_env()) as client:
            for language, code in programs.items():
                # The same valid solution must pass, fail a mismatched answer and reject invalid syntax.
                for status, program, answer in [('AC', code, '7'), ('WA', code, '8'), ('CE', 'invalid {', '7')]:
                    with self.subTest(language=language, expected=status):
                        case = {'input': '2 5\n', 'expectedOutput': answer}
                        result = execute_case(client, program, case, 2000, 65536, language=language)
                        print(language, status, result, flush=True)
                        self.assertEqual(result['status'], status)


if __name__ == '__main__':
    unittest.main()

