class Kalascan < Formula
  desc "Security & malware scanner for Git repositories and IDE extensions"
  homepage "https://github.com/wahidhendrawan/KalaScan"
  url "https://github.com/wahidhendrawan/KalaScan/releases/download/v1.27.0/kalascan-universal-apple-darwin.tar.gz"
  sha256 "4e38da64b41536d0e72d79798b1e38a32005b51e51acba12ed5a6269003be7b9"
  license "GPL-3.0-only"

  def install
    bin.install "kalascan"
  end

  test do
    assert_match(/kalascan/, shell_output("#{bin}/kalascan --version"))
  end
end
