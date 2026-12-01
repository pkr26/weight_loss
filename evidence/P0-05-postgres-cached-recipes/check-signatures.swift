import CryptoKit
import Foundation

struct Request: Decodable {
    let id: String
    let message: Data
    let signature: Data
}

struct Batch: Decodable {
    let publicKey: Data
    let requests: [Request]
}

let payload = FileHandle.standardInput.readDataToEndOfFile()
let batch = try JSONDecoder().decode(Batch.self, from: payload)
let key = try Curve25519.Signing.PublicKey(rawRepresentation: batch.publicKey)
let verdicts = batch.requests.map { request in
    ["id": request.id, "valid": key.isValidSignature(request.signature, for: request.message)] as [String: Any]
}
let data = try JSONSerialization.data(withJSONObject: verdicts, options: [.sortedKeys])
FileHandle.standardOutput.write(data)
